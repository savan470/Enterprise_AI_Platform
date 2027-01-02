"""Use the worker's existing Qdrant lock, client and encoder."""
from datetime import datetime, timedelta, timezone

from qdrant_client import models

from app.agent.tools import sanitize, TOOLS
from app.rag.ranking import DENSE, REVISIONS

COLLECTION = "agent_memory"


def remember(index, owner, rid, summary):
    if summary.status != "complete":
        return
    # Do not vectorize free-form objectives, drafts, approval data or retrieved text.
    topics = []
    for item in summary.operations:
        name = item["tool"]
        if name not in TOOLS or TOOLS[name].approval or name in ("summary_report", "draft_email"):
            continue
        detail = item.get("task", "")
        if detail not in ("churn", "ticket", "segment", "revenue"):
            detail = ""
        topics.append((name + " " + detail).strip())
    if not topics:
        return
    text = "Completed analysis: " + ", ".join(dict.fromkeys(topics))
    now = datetime.now(timezone.utc)
    payload = dict(owner=owner, run_id=str(rid), summary_redacted=text,
                   created_at=now.isoformat(), expires_at=(now + timedelta(days=7)).isoformat(),
                   revision=REVISIONS[DENSE])
    with index.lock:
        client = index.client
        if not client.collection_exists(COLLECTION):
            client.create_collection(COLLECTION, vectors_config=models.VectorParams(
                size=384, distance=models.Distance.COSINE))
        vector = index.models.embed([text])[0]
        client.upsert(COLLECTION, points=[models.PointStruct(id=str(rid), payload=payload,
                                                            vector=vector)], wait=True)


def recall(index, owner, goal):
    with index.lock:
        if not index.client or not index.client.collection_exists(COLLECTION):
            return []
        scope = models.Filter(must=[
            models.FieldCondition(key="owner", match=models.MatchValue(value=owner)),
            models.FieldCondition(key="revision", match=models.MatchValue(value=REVISIONS[DENSE])),
            models.FieldCondition(key="expires_at",
                                  range=models.DatetimeRange(gt=datetime.now(timezone.utc)))])
        points = index.client.query_points(COLLECTION, query=index.models.embed([goal])[0],
                                           query_filter=scope, limit=3, score_threshold=0.2).points
        return [sanitize(p.payload["summary_redacted"])[:200] for p in points]
