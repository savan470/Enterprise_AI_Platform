"""Offline exclusive owner. Calibrate on non-golden probes before opening the test CSV."""
import csv
import json
from pathlib import Path
from statistics import mean
from time import perf_counter

from app.rag.index import Index, ROOT
from app.rag.parse import digest, parse
from app.rag.ranking import content, fuse, passage, DENSE, CROSS
from scripts.cache_models import REVISIONS

GOLDEN = Path("docs/golden.csv")
GOLDEN_SHA = "831418f558c97b76786199c271bf8bb29a5238ef885bd3dfc8b2325a2731be6c"
PROBES = [
    ("What is the IT shift handover code?", True),
    ("How does the sales quality checklist verify proposals?", True),
    ("Which records does the HR role directory use?", True),
    ("How does support review monthly bottlenecks?", True),
    ("What should the finance team do during a shift handover?", True),
    ("What is the lunar allowance for staff?", False),
    ("How do I renew a fishing permit?", False),
    ("What is the policy on free concert tickets?", False),
    ("Can we claim expenses for a submarine expedition?", False),
    ("Do you offer pet insurance for parrots?", False),
]


def cases():
    if digest(GOLDEN.read_bytes().replace(b"\r\n", b"\n")) != GOLDEN_SHA:
        raise ValueError("Golden dataset changed")
    with GOLDEN.open(encoding="utf-8-sig") as f:
        result = list(csv.DictReader(f))
    if len(result) != 20:
        raise ValueError("Expected 20 cases")
    return result


def calibrate(index):
    points = []
    for query, expected in PROBES:
        rank = index.rerank(query, fuse(index.dense(query), index.lexical.search(query)))
        value = next((score for k, score in rank.items()
                      if content(query) & content(passage(index.chunks[k]))), -100.)
        points.append(dict(query=query, expected=expected, top=value))
    values = sorted(set(p["top"] for p in points if p["top"] > -100))
    candidates = [0.] + [(lo+hi)/2 for lo,hi in zip(values,values[1:])]
    def quality(t):
        return sum((p["top"] > t) == p["expected"] for p in points)
    threshold = max(candidates, key=lambda t: (quality(t), -abs(t)))
    result = dict(revision=REVISIONS[CROSS], generation=index.generation, probes=points,
                  threshold=threshold, correct=quality(threshold))
    path = index.root / "calibration.json"
    path.write_text(json.dumps(result, indent=2))
    index.threshold = threshold
    return result


def timed(fn, *args):
    start = perf_counter()
    out = fn(*args)
    return out, (perf_counter()-start)*1000


def benchmark(index):
    calibration = calibrate(index)
    result = dict(generation=index.generation, chunks=len(index.chunks),
                  documents=len(index.docs), calibration=calibration, encoder=REVISIONS[DENSE],
                  golden_sha256=GOLDEN_SHA, queries=[])
    for row in cases():
        query = row["user_input"]
        bm, b = timed(index.lexical.search, query)
        dense, d = timed(index.dense, query)
        rrf, f = timed(fuse, bm, dense)
        ranked, r = timed(index.rerank, query, rrf)
        details = {}
        for name, ranks, latency in (("bm25", bm, b), ("vector", dense, d),
                                     ("rrf", rrf, b+d+f), ("reranked", ranked, b+d+f+r)):
            chunks = [index.chunks[k] for k in ranks]
            rank = next((i for i,c in enumerate(chunks,1)
                         if c["filename"] == row["expected_source"] and c["page"] == int(row["page"])),0)
            details[name] = dict(rank=rank, latency_ms=latency,
                                 sources=[c["filename"] for c in chunks[:4]])
        result["queries"].append(dict(id=row["id"], expected=row["expected_source"], methods=details))
    result["summary"] = {}
    for mode in details:
        scores = [q["methods"][mode] for q in result["queries"]]
        ranks = [s["rank"] for s in scores]
        result["summary"][mode] = dict(hit1=mean(v==1 for v in ranks),
            hit4=mean(1 <= v <= 4 for v in ranks), mrr=mean(1/v if v else 0 for v in ranks),
            latency_ms=mean(s["latency_ms"] for s in scores))
    return result


def validate(index):
    corpus = json.loads(Path("reports/corpus_manifest.json").read_text())
    assert len(index.docs) == len(corpus) == 50
    by_page = {}
    for c in index.chunks.values():
        by_page.setdefault((c["filename"],c["page"]), []).append(c)
    overlaps = 0
    for row in corpus:
        name = row["filename"]
        source = (Path("data/corpus")/name).read_bytes()
        assert digest(source) == row["sha256"]
        for page in parse(name,source,row["section"],row["date"]):
            end = 0
            for chunk in sorted(by_page[name,page.number],key=lambda c:c["ordinal"]):
                a,b = chunk["start"],chunk["end"]
                assert a <= end < b and chunk["text_redacted"] == page.text[a:b]
                assert chunk["department"] == row["department"] and chunk["section"] == row["section"]
                if end:
                    assert len(index.models.offsets(page.text[a:end])) == 30
                    overlaps += 1
                end = b
            assert end == len(page.text)
    return overlaps


if __name__ == "__main__":
    index = Index()
    index.open()
    try:
        overlaps = validate(index)
        result = benchmark(index)
        result["overlaps"] = overlaps
        Path("reports/retrieval_metrics.json").write_text(json.dumps(result, indent=2)+"\n")
        print("calibration", result["calibration"]["correct"],index.threshold)
        print(result["chunks"],overlaps,result["summary"])
    finally:
        index.close()
