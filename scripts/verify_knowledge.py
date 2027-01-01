"""Reopen the local application and verify the completed export without generation."""
import asyncio
import json
from pathlib import Path
from statistics import mean
from uuid import UUID

from app.rag.chat import rewrite
from scripts.export_answers import OUTPUT, cases, local_server


def normalized(text):
    return " ".join(text.casefold().split())


async def verify():
    rows = [json.loads(line) for line in OUTPUT.read_text().splitlines()]
    expected = {case["id"]: case for case in cases()}
    assert len(rows) == len(expected) == len({r["session_id"] for r in rows})
    assert set(expected) == {r["id"] for r in rows}
    ids = [UUID(row["request_id"]) for row in rows]
    assert len(set(ids)) == len(rows)
    references = 0
    async with local_server() as (app, client):
        index = app.state.index
        for row in rows:
            case = expected[row["id"]]
            assert all(row[key] == val for key, val in case.items())
            assert row["index_version"] == index.generation and not row["error"]
            assert row["events"] == ["meta", "delta", "usage", "done"]
            source = f"[Source: {case['expected_source']}, Page {case['page']}]"
            assert row["citations"] == [source] and row["response"].endswith(source)
            sentence = row["response"].removesuffix(source).strip()
            assert sentence and any(sentence in text and ref == source for text, ref in
                                    zip(row["retrieved_contexts"], row["retrieved_sources"], strict=True))
            references += normalized(case["reference"]) in normalized(sentence)
            response = await client.get(f"/sessions/{row['session_id']}/messages")
            response.raise_for_status()
            messages = response.json()["messages"]
            assert [(m["seq"], m["role"], m["complete"]) for m in messages] == [
                (1, "user", True), (2, "assistant", True)]
            assert messages[0]["content"] == case["user_input"]
            assert messages[1]["content"] == row["response"]
            assert messages[1]["citations"] == row["citations"]
            if row["id"] == "G01":
                recent = messages
        with app.state.db.connect() as conn:
            ledger = conn.execute("""SELECT request_id,input_tokens,output_tokens,cost_usd
                FROM usage WHERE request_id=ANY(%s) AND state='reconciled' AND NOT estimated""",
                                  (ids,)).fetchall()
            audits = conn.execute("""SELECT count(DISTINCT request_id) FROM audit
                WHERE request_id=ANY(%s) AND event='chat' AND outcome='allowed'""",
                                  (ids,)).fetchone()[0]
        assert audits == len(ledger) == len(rows)
        actual = {rid: (i, o, float(c)) for rid, i, o, c in ledger}
        for rid, row in zip(ids, rows, strict=True):
            u = row["usage"]
            assert actual[rid] == (u["input_tokens"], u["output_tokens"], u["cost_usd"])
        question = "How many can I carry forward?"
        standalone, degraded = await rewrite(None, question, recent, "")
        result = await asyncio.to_thread(index.search, question, standalone)
        assert not degraded and not result["degraded"]
        first = result["hits"][0]["filename"]
        assert first == "carry.docx"
        # Fixture only. Exercise the extra vector branch without a provider call.
        expanded = await asyncio.to_thread(index.search, question, standalone,
                                           hypothetical="Unused leave may carry forward.")
        assert expanded["hits"][0]["filename"] == first and not expanded["degraded"]
        return dict(generation=index.generation, freeze=rows[0]["freeze"],
                    restored_sessions=len(rows), verified_cited_spans=len(rows),
                    expected_source_and_page=len(rows), reference_substrings=references,
                    reconciled_requests=len(ledger), allowed_audits=audits,
                    input_tokens=sum(r[1] for r in ledger), output_tokens=sum(r[2] for r in ledger),
                    cost_usd=float(sum(r[3] for r in ledger)),
                    mean_first_delta_ms=mean(r["first_delta_ms"] for r in rows),
                    mean_response_ms=mean(r["latency_ms"] for r in rows),
                    rewrite=standalone, first_source=first, fixture_hyde_source=first)


if __name__ == "__main__":
    report = asyncio.run(verify())
    Path("reports/knowledge_verification.json").write_text(json.dumps(report, indent=2)+"\n")
    print(report)
