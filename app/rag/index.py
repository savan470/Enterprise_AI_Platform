"""Single-owner, generation-scoped Qdrant and BM25 snapshots."""
import fcntl
import json
import math
from pathlib import Path
from threading import RLock
from uuid import uuid5, NAMESPACE_URL

from fastapi import HTTPException
from qdrant_client import QdrantClient, models

from app.rag.parse import digest, document_id, parse
from app.rag.ranking import CROSS, DENSE, Encoders, Lexical, content, fuse, passage, pieces
from scripts.cache_models import REVISIONS

COLLECTION = "enterprise_chunks"
ROOT = Path("artifacts/knowledge")


def identity(items):
    return digest(json.dumps(items, sort_keys=True, ensure_ascii=False).encode())


def scope(generation):
    return models.Filter(must=[
        models.FieldCondition(key=k, match=models.MatchValue(value=v))
        for k, v in (("generation", generation), ("acl", "staff"))])


def point_id(chunk):
    return str(uuid5(NAMESPACE_URL, "/".join(str(chunk[k]) for k in
                     ("generation", "document_id", "page", "ordinal"))))


class Index:
    def __init__(self, root=ROOT, database=None, encoders=None, threshold=None):
        self.root, self.db = root, database
        self.models = encoders or Encoders()
        self.lock = RLock()
        self.generation, self.docs, self.chunks = None, [], {}
        self.threshold = threshold
        self.client = self.owner = None
        self.broken = False

    def open(self):
        self.root.mkdir(parents=True, exist_ok=True)
        self.owner = (self.root / "owner.lock").open("a")
        try:
            fcntl.flock(self.owner, fcntl.LOCK_EX | fcntl.LOCK_NB)
            self.client = QdrantClient(path=str(self.root / "qdrant"))
            if not self.client.collection_exists(COLLECTION):
                self.client.create_collection(COLLECTION, vectors_config=models.VectorParams(
                    size=384, distance=models.Distance.COSINE))
            active = self.root / "active.json"
            if active.exists():
                self.restore(active)
        except Exception:
            self.close()
            self.broken = True
            raise

    def close(self):
        if self.client:
            self.client.close()
            self.client = None
        if self.owner:
            self.owner.close()
            self.owner = None

    def restore(self, path):
        state = json.loads(path.read_text())
        docs, chunks, generation = state["documents"], state["chunks"], state["generation"]
        if (generation != identity([REVISIONS[DENSE], docs]) or identity(chunks) != state["checksum"]
                or REVISIONS[DENSE] != state["revision"]):
            raise ValueError("Index metadata changed")
        lexical = Lexical(chunks)
        try:
            self.verify(generation, chunks, lexical)
        except ValueError:
            # Reconstruct damaged vectors only from the checksum-verified canonical chunks.
            vectors = self.models.embed([passage(c) for c in chunks.values()])
            self.client.delete(COLLECTION, points_selector=scope(generation), wait=True)
            self.client.upsert(COLLECTION, points=[models.PointStruct(id=k, payload=c, vector=v)
                               for (k, c), v in zip(chunks.items(), vectors, strict=True)], wait=True)
            self.verify(generation, chunks, lexical)
        calibration = self.root / "calibration.json"
        if self.threshold is None and calibration.exists():
            config = json.loads(calibration.read_text())
            if config["revision"] == REVISIONS[CROSS] and config["generation"] == generation:
                self.threshold = config["threshold"]
        self.persist_docs(docs, generation)
        self.docs, self.chunks, self.generation, self.lexical = docs, chunks, generation, lexical

    def points(self, generation):
        points, cursor = {}, None
        while True:
            page, cursor = self.client.scroll(COLLECTION, scroll_filter=scope(generation),
                                              limit=128, offset=cursor, with_vectors=True)
            points.update({p.id:p for p in page})
            if cursor is None:
                return points

    def verify(self, generation, chunks, lexical):
        points = self.points(generation)
        if set(points) != set(chunks) or set(lexical.keys) != set(chunks):
            raise ValueError("Mismatched index membership")
        for key, chunk in chunks.items():
            point = points[key]
            if (point.payload != chunk or key != point_id(chunk) or len(point.vector) != 384
                    or not math.isclose(math.hypot(*point.vector), 1, abs_tol=1e-5)
                    or digest(chunk["text_redacted"].encode()) != chunk["sha256"]):
                raise ValueError("Invalid point")

    def persist_docs(self, docs, generation):
        if self.db is not None:
            with self.db.connect() as conn, conn.cursor() as cursor:
                cursor.executemany("""INSERT INTO documents(id,generation,filename,sha256,effective_date,acl)
                    VALUES (%s,%s,%s,%s,%s,'staff')
                    ON CONFLICT(id) DO UPDATE SET generation=excluded.generation
                    WHERE documents.generation <> excluded.generation""",
                    [(d["id"], generation, d["filename"], d["sha256"], d["date"]) for d in docs])

    def ingest(self, filename, blob, section, effective, media):
        with self.lock:
            if self.broken or not self.client:
                raise HTTPException(503)
            fingerprint = digest(blob)
            for doc in self.docs:
                if doc["filename"].casefold() == filename.casefold() and doc["sha256"] != fingerprint:
                    raise HTTPException(409)
            pages = parse(filename, blob, section, effective, media)
            for doc in self.docs:
                if doc["sha256"] == fingerprint:
                    return self.receipt(doc["id"], True)
            uid = document_id(blob)
            docs = self.docs + [dict(id=uid, filename=filename, date=effective, sha256=fingerprint,
                                     section=section, pages=pages[-1].number)]
            generation = identity([REVISIONS[DENSE], docs])
            new, ordinals = [], {}
            for page in pages:
                offsets = self.models.offsets(page.text)
                size = 180 - len(self.models.offsets(page.section)) - 2
                if size <= 30 or not offsets:
                    raise HTTPException(422)
                for a, b, text in pieces(page.text, offsets, size):
                    ordinal = ordinals.get(page.number, 0)
                    ordinals[page.number] = ordinal + 1
                    item = dict(document_id=uid, filename=filename, date=effective, page=page.number,
                                department=page.department, section=page.section, ordinal=ordinal,
                                start=a, end=b, text_redacted=text, sha256=digest(text.encode()),
                                generation=generation, acl="staff")
                    if len(self.models.offsets(passage(item))) > 254:
                        raise HTTPException(422)
                    new.append(item)
            if not new or len(new) > 1000:
                raise HTTPException(422)
            # Copy previous vectors into the staged generation. Only new text is embedded.
            old = self.points(self.generation) if self.generation else {}
            records = [(dict(c, generation=generation), old[k].vector) for k, c in self.chunks.items()]
            vectors = self.models.embed([passage(c) for c in new])
            records.extend(zip(new, vectors, strict=True))
            chunks = {point_id(c): c for c, _ in records}
            lexical = Lexical(chunks)
            for start in range(0, len(records), 64):
                self.client.upsert(COLLECTION, points=[models.PointStruct(
                    id=point_id(c), payload=c, vector=v) for c,v in records[start:start+64]], wait=True)
            self.verify(generation, chunks, lexical)
            state = dict(documents=docs, generation=generation, revision=REVISIONS[DENSE],
                         chunks=chunks, checksum=identity(chunks))
            active, previous = self.root / "active.json", self.root / "previous.json"
            temp = active.with_suffix(".tmp")
            temp.write_text(json.dumps(state))
            self.persist_docs(docs, generation)
            if active.exists():
                backup = previous.with_suffix(".tmp")
                backup.write_bytes(active.read_bytes())
                backup.replace(previous)
            temp.replace(active)
            self.docs, self.chunks, self.generation, self.lexical = docs, chunks, generation, lexical
            return self.receipt(uid, False)

    def receipt(self, uid, duplicate):
        return dict(document_id=uid, generation=self.generation, duplicate=duplicate,
                    chunks=sum(c["document_id"] == uid for c in self.chunks.values()))

    def dense(self, text):
        vectors = self.models.embed([text])
        found = self.client.query_points(COLLECTION, query=vectors[0],
                                         query_filter=scope(self.generation), limit=20).points
        return {p.id:p.score for p in sorted(found, key=lambda p: (-p.score, p.id))
                if p.id in self.chunks}

    def rerank(self, query, fused):
        keys = list(fused)[:12]
        scores = self.models.score(query, [passage(self.chunks[k]) for k in keys])
        if not all(math.isfinite(v) for v in scores):
            raise ValueError("Invalid logit")
        return dict(sorted(zip(keys, scores, strict=True), key=lambda pair: (-pair[1], pair[0])))

    def search(self, query, rewritten=None, k=4, mode="hybrid", hypothetical=None):
        with self.lock:
            if self.broken or not self.client or not self.generation:
                raise HTTPException(503)
            standalone = rewritten or query
            dense = self.dense(standalone)
            degraded, ranking, fused, scores = False, "vector", {}, dense
            if mode == "hybrid":
                extra = self.dense(hypothetical) if hypothetical else {}
                fused = fuse(dense, self.lexical.search(query), extra)
                try:
                    scores, ranking = self.rerank(standalone, fused), "cross_encoder"
                except Exception:
                    scores, ranking, degraded = fused, "rrf", True
            hits = []
            for key, score in scores.items():
                chunk = self.chunks[key]
                if chunk["acl"] != "staff" or chunk["generation"] != self.generation:
                    continue
                if mode == "hybrid":
                    if not (content(standalone) & content(passage(chunk))):
                        continue
                    if not degraded and score <= (self.threshold or 0):
                        continue
                hits.append(dict(chunk_id=key, score=score, rrf=fused.get(key),
                                 text=chunk["text_redacted"], **{n:chunk[n] for n in
                                 ("filename", "page", "section", "date")}))
                if len(hits) == k:
                    break
            return dict(hits=hits, ranking=ranking, degraded=degraded)
