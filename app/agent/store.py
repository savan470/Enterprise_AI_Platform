"""Durable run transitions. Never hold a DB transaction during inference."""
import json
from time import monotonic
from uuid import uuid4

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from app.agent.tools import Report, TOOLS, sanitize
from app.db import Database
from app.rag.memory import Conversations


def totals(conn, rid):
    i, o, cost, estimated = conn.execute("""SELECT coalesce(sum(input_tokens),0),
        coalesce(sum(output_tokens),0), coalesce(sum(cost_usd),0), coalesce(bool_or(estimated),false)
        FROM usage WHERE run_id=%s""", (rid,)).fetchone()
    return dict(input_tokens=int(i), output_tokens=int(o), cost_usd=float(cost), estimated=estimated)


def owned(conn, rid, owner):
    row = conn.execute("""SELECT goal_redacted, state, steps, report, session_id FROM runs
                        WHERE id=%s AND owner=%s""", (rid,owner)).fetchone()
    if not row:
        raise HTTPException(404)
    return row


def operations(conn, rid):
    rows = conn.execute("""SELECT n,tool,public_reason,outcome FROM steps
                            WHERE run_id=%s ORDER BY n""", (rid,))
    return [dict(n=n, tool=t, public_reason=p, **o) for n,t,p,o in rows]


def approvals(conn, rid):
    rows = conn.execute("""SELECT id,n,tool,state,receipt FROM pending_action
                           WHERE run_id=%s ORDER BY n""", (rid,))
    return [dict(action_id=str(a), n=n, tool=t, state=s, receipt=r) for a,n,t,s,r in rows]


def highlights(steps):
    lines = []
    for step in steps:
        tool = step["tool"]
        result = step.get("result",{})
        if tool == "predict":
            prediction = result["result"]
            if step["task"] == "churn":
                level = "above or at" if prediction["label"] else "below"
                lines.append(f"Churn probability {prediction['probability']:.1%}, {level} "
                             f"the {prediction['threshold']:.0%} review threshold.")
            else:
                lines.append(step["task"].capitalize()+" prediction available.")
        elif tool == "query_sales":
            lines.append(f"{result['transactions']} sale lines total GBP {result['total']}.")
        elif tool == "hybrid_search":
            lines.append("Policy evidence " + " ".join(result["citations"]))
        elif "receipt" in step:
            lines.append("Mock email recorded." if tool=="send_email" else "Mock CRM updated.")
    return " ".join(lines) or "No business result to report."


def report(conn, rid, owner):
    goal, state, n, _, _ = owned(conn, rid, owner)
    steps = operations(conn, rid)
    good = [s for s in steps if s["status"] == "ok"]
    bad = [s["tool"] for s in steps if s["status"] not in ("ok","pending")]
    pending = [s["tool"] for s in steps if s["status"] == "pending"]
    if state in ("cancelled","failed","limited"):
        pending.append("Review unfinished objective before starting any new run")
    return Report(objective=goal, summary=highlights(good), status=state, iterations=n, operations=steps,
                  completed=[s["tool"] for s in good], failed=bad, remaining=bad + pending,
                  predictions=[s["result"] for s in good if s["tool"] == "predict"],
                  citations=[c for s in good if s["tool"] == "hybrid_search"
                             for c in s["result"]["citations"]],
                  approvals=approvals(conn, rid), usage=totals(conn, rid))


def public(step):
    detail = {k:v for k,v in step.items() if k not in ("n","tool","public_reason")}
    return dict(n=step["n"], tool=step["tool"], public_reason=step["public_reason"],
                outcome=json.dumps(detail, separators=(",", ":")))


def audit(conn, request_id, actor, rid, event, outcome, **details):
    Database.record(conn, request_id, actor, event, outcome, dict(run_id=str(rid), **details), str(rid))


def close_run(conn, request_id, actor, rid, status, reason):
    owner = conn.execute("""UPDATE runs SET state=%s,updated_at=now()
        WHERE id=%s AND state IN ('running','pending') RETURNING owner""", (status,rid)).fetchone()
    if not owner:
        return
    summary = report(conn, rid, owner[0])
    if reason:
        summary.remaining.append(reason)
    conn.execute("UPDATE runs SET report=%s WHERE id=%s", (summary.model_dump_json(),rid))
    event = {"cancelled":"agent_cancelled","limited":"budget_exhausted",
             "complete":"agent_complete","failed":"agent_failed"}[status]
    audit(conn,request_id,actor,rid,event,status,reason=reason,steps=summary.iterations,**summary.usage)
    return summary


def recover(db):
    # Only called by the worker holding the exclusive local storage lock.
    with db.connect() as conn:
        for (rid,) in conn.execute("SELECT id FROM runs WHERE state='running' FOR UPDATE"):
            close_run(conn, uuid4(), "system", rid, "failed", "Interrupted by restart")


class Run:
    def __init__(self, request, rid):
        self.db = request.app.state.db
        self.actor = request.state.actor
        self.req = request.state.request_id
        self.rid = rid or uuid4()
        self.resume = rid is not None
        self.model = request.app.state.settings.gemini_model
        self.started = monotonic()

    def event(self, conn, name, outcome, **details):
        audit(conn,self.req,self.actor,self.rid,name,outcome,
              latency_ms=round((monotonic()-self.started)*1000),**details)

    def start(self, goal, session_id):
        if self.actor != "operator":
            raise HTTPException(403)
        with self.db.connect() as conn:
            if self.resume:
                owned(conn,self.rid,self.actor)
                if not conn.execute("""UPDATE runs SET state='running',updated_at=now()
                        WHERE id=%s AND owner=%s AND state='resumable' RETURNING id""",
                        (self.rid,self.actor)).fetchone():
                    raise HTTPException(409)
            else:
                if session_id:
                    Conversations.owned(conn,session_id,self.actor)
                conn.execute("""INSERT INTO runs
                    (id,owner,session_id,goal_redacted,state,steps,max_tokens,max_usd,updated_at)
                    VALUES (%s,%s,%s,%s,'running',0,12000,0,now())""",
                    (self.rid,self.actor,session_id,goal))
            self.event(conn,"agent_resumed" if self.resume else "agent_created","running")

    def snapshot(self):
        with self.db.connect() as conn:
            conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            _,state,n,text,_ = owned(conn,self.rid,self.actor)
            usage = totals(conn,self.rid)
            return dict(run_id=str(self.rid), state=state, report=text, iterations=n,
                        steps=[public(s) for s in operations(conn,self.rid)],
                        approvals=approvals(conn,self.rid), spent_usd=usage["cost_usd"], usage=usage)

    def context(self):
        with self.db.connect() as conn:
            goal,_,_,_,sid = owned(conn,self.rid,self.actor)
            recent = []
            if sid:
                Conversations.owned(conn,sid,self.actor)
                recent = [sanitize(m["content"])[:140] for m in Conversations.rows(conn,sid,6,True)
                          if m["role"] == "user"]
            steps = operations(conn,self.rid)
            observations = []
            for step in steps[-5:]:
                data = {k:v for k,v in step.items() if k in ("tool","status","task","reason")}
                if step["tool"] in ("predict","query_sales","external_fetch"):
                    data["result"] = str(step.get("result",""))[:200]
                if step["tool"] == "hybrid_search":
                    data["sources"] = step.get("result",{}).get("citations",[])
                observations.append(data)
            crm = {}
            if "crm" in goal.lower() and "telco:demo" in goal:
                row = conn.execute("SELECT version FROM crm WHERE customer_id=%s",("telco:demo",)).fetchone()
                if row:
                    crm["telco:demo"] = row[0]
            return dict(goal=goal, session=recent, observations=observations,crm_versions=crm,
                        corrected=any(s["tool"]=="invalid" for s in steps),
                        approvals=[(a["tool"],a["state"]) for a in approvals(conn,self.rid)])

    def next_step(self):
        with self.db.connect() as conn:
            row = conn.execute("""UPDATE runs SET steps=steps+1,updated_at=now()
                WHERE id=%s AND state='running' AND steps<15 RETURNING steps""",
                (self.rid,)).fetchone()
            if not row:
                return None
            self.event(conn,"planner_decision","started",n=row[0],model_version=self.model)
            return row[0]

    def record(self, n, name, args, outcome):
        with self.db.connect() as conn:
            purpose = TOOLS[name].description if name in TOOLS else (
                "Finalize the execution report" if name == "finish" else "Validate planner selection")
            conn.execute("""INSERT INTO steps(run_id,n,tool,args_redacted,outcome,public_reason)
                VALUES (%s,%s,%s,%s,%s,%s)""", (self.rid,n,name,Jsonb(args),Jsonb(outcome),purpose))
            self.event(conn,"tool_selected",outcome["status"],n=n,tool=name,**totals(conn,self.rid))

    def repeated(self, name, args):
        with self.db.connect() as conn:
            return bool(conn.execute("""SELECT 1 FROM steps
                WHERE run_id=%s AND tool=%s AND args_redacted=%s""",
                (self.rid,name,Jsonb(args))).fetchone())

    def observed(self,n,name,outcome):
        with self.db.connect() as conn:
            conn.execute("UPDATE steps SET outcome=%s WHERE run_id=%s AND n=%s",
                         (Jsonb(outcome),self.rid,n))
            event = "tool_executed" if outcome["status"] == "ok" else "tool_failed"
            self.event(conn,event,outcome["status"],tool=name,n=n,reason=outcome.get("reason"))
            return public(operations(conn,self.rid)[-1])

    def finish(self, status, reason=""):
        with self.db.connect() as conn:
            if not conn.execute("SELECT id FROM runs WHERE id=%s AND state='running' FOR UPDATE",
                                (self.rid,)).fetchone():
                return None
            return close_run(conn,self.req,self.actor,self.rid,status,reason)
