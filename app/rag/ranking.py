"""Local CPU encoders and deterministic fusion. No model downloads or network fallback."""
from collections import defaultdict
import os
from pathlib import Path
import re

import numpy as np
from rank_bm25 import BM25Okapi

from scripts.cache_models import REVISIONS

DENSE = "sentence-transformers/all-MiniLM-L6-v2"
CROSS = "cross-encoder/ms-marco-MiniLM-L-6-v2"
STOP = set(("what which does can how much do is on the of for and to in are or it a an at as "
            "from that have when where who my i may after with by about per within many must "
            "should receive required will their me please tell give policy policies employee staff "
            "this they if be before long new days get we").split())


def terms(text):
    return re.findall(r"[a-z0-9]+(?:[-.][a-z0-9]+)*", text.casefold())


def content(text):
    return {t.rstrip("s") for t in terms(text) if t not in STOP and len(t) > 1}


def fuse(*lists):
    fused = defaultdict(float)
    for ranking in lists:
        for rank, key in enumerate(dict.fromkeys(ranking), 1):
            fused[key] += 1 / (60 + rank)
    return dict(sorted(fused.items(), key=lambda item: (-item[1], item[0])))


def snapshot(name):
    return Path("artifacts/hub") / ("models--" + name.replace("/", "--")) / "snapshots" / REVISIONS[name]


def memory_check():
    for line in Path("/proc/meminfo").read_text().splitlines():
        if line.startswith("MemAvailable:") and int(line.split()[1]) < 900_000:
            raise RuntimeError("Insufficient memory for model load")


class Encoders:
    dense = cross = None

    def encoder(self):
        if self.dense is None:
            memory_check()
            os.environ.setdefault("TOKENIZERS_PARALLELISM", "false")
            from sentence_transformers import SentenceTransformer
            import torch
            torch.set_num_threads(min(4, torch.get_num_threads()))
            self.dense = SentenceTransformer(str(snapshot(DENSE)), device="cpu", local_files_only=True)
        return self.dense

    def offsets(self, text):
        return self.encoder().tokenizer(text, add_special_tokens=False, return_offsets_mapping=True,
                                        truncation=False, verbose=False)["offset_mapping"]

    def embed(self, texts):
        values = self.encoder().encode(texts, normalize_embeddings=True, batch_size=8,
                                       show_progress_bar=False)
        if values.shape != (len(texts), 384) or not np.allclose(np.linalg.norm(values, axis=1), 1):
            raise ValueError("Embedding mismatch")
        return values.tolist()

    def score(self, query, passages):
        if self.cross is None:
            memory_check()
            from sentence_transformers import CrossEncoder
            self.cross = CrossEncoder(str(snapshot(CROSS)), device="cpu", local_files_only=True)
        from torch.nn import Identity
        return self.cross.predict([(query, text) for text in passages], batch_size=4,
                                  activation_fct=Identity(), show_progress_bar=False).tolist()


class Lexical:
    def __init__(self, chunks):
        self.keys = sorted(chunks)
        self.index = BM25Okapi([terms(passage(chunks[k])) for k in self.keys])

    def search(self, query):
        scores = self.index.get_scores(terms(query))
        # Very small collections can assign zero or negative IDF to exact terms.
        matches = [(self.keys[i], float(s)) for i, s in enumerate(scores)
                   if any(t in self.index.doc_freqs[i] for t in terms(query))]
        return dict(sorted(matches, key=lambda r: (-r[1], r[0]))[:20])


def passage(chunk):
    return chunk["section"] + "\n" + chunk["text_redacted"]


def pieces(text, offsets, size, overlap=30):
    """Prefer paragraphs, then sentence endings, then word breaks within the token budget."""
    if size <= overlap or not offsets:
        raise ValueError("Invalid token window")

    def boundary(start, stop, patterns):
        if not patterns:
            return stop
        minimum = start + max(overlap + 1, int(size * .65))
        for i in range(stop, minimum - 1, -1):
            if patterns[0].search(text[offsets[i-1][1]-1:offsets[i][0]]):
                return i
        return boundary(start, stop, patterns[1:])

    cuts = (re.compile(r"\n\s*\n"), re.compile(r"[.!?]\s"), re.compile(r"\s"))
    start = 0
    while start < len(offsets):
        stop = min(start+size, len(offsets))
        if stop < len(offsets):
            stop = boundary(start, stop, cuts)
        a = offsets[start][0] if start else 0
        b = offsets[stop][0] if stop < len(offsets) else len(text)
        yield a, b, text[a:b]
        if stop == len(offsets):
            break
        start = stop - overlap
