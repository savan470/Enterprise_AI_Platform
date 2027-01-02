"""The sole mock effect boundary. Lock, decide, execute and audit in one transaction."""
from datetime import timedelta
from hmac import compare_digest
import json
from uuid import uuid4

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from app.agent.store import audit, close_run
from app.agent.tools import Receipt, Version, TOOLS, validate
from app.rag.index import identity
from app.security import authenticate


def fingerprint(aid, rid, n, owner, name, payload, expiry):
    return identity([str(aid), str(rid), n, owner, name, payload, expiry.isoformat()])


def preview(row):
    aid,rid,tool,payload,state,expiry = row
    return dict(action_id=str(aid), run_id=str(rid), tool=tool, payload=payload,
                state=state, expires_at=expiry.isoformat())


def propose(run, n, name, args):
    if run.actor != "operator" or not TOOLS[name].approval or type(args) is not TOOLS[name].args:
        raise HTTPException(403)
    payload = args.model_dump(mode="json")
    aid = uuid4()
    with run.db.connect() as conn:
        row = conn.execute("""UPDATE runs SET state='pending',updated_at=now()
            WHERE id=%s AND owner=%s AND state='running' AND steps=%s
            RETURNING updated_at""", (run.rid,run.actor,n)).fetchone()
        if not row:
            raise HTTPException(409)
        expiry = row[0] + timedelta(minutes=10)
        digest = fingerprint(aid,run.rid,n,run.actor,name,payload,expiry)
        conn.execute("""INSERT INTO steps(run_id,n,tool,args_redacted,outcome,public_reason)
             VALUES (%s,%s,%s,%s,%s,%s)""", (run.rid,n,name,Jsonb(payload),
             Jsonb(dict(status="pending")),TOOLS[name].description))
        conn.execute("""INSERT INTO pending_action
            (id,run_id,n,tool,payload,payload_hash,state,expires_at)
            VALUES (%s,%s,%s,%s,%s,%s,'pending',%s)""",
            (aid,run.rid,n,name,Jsonb(payload),digest,expiry))
        run.event(conn,"tool_selected","pending",tool=name,n=n)
        run.event(conn,"approval_requested","pending",tool=name,n=n,action_id=str(aid))
    return preview((aid,run.rid,name,payload,"pending",expiry))


def resolve(conn, request, aid, decision=None, comment=None):
    # A missing decision can only expire a proposal, never authorize it.
    actor, req = request.state.actor, request.state.request_id
    if decision is not None:
        role = authenticate(request.headers.getlist("x-api-key"),request.app.state.settings)
        if role != "reviewer" or actor != role or decision not in ("approve","reject"):
            raise HTTPException(403)
    row = conn.execute("""SELECT a.run_id,a.n,a.tool,a.payload,a.payload_hash,a.state,
            a.expires_at,r.owner,r.state,s.tool,s.args_redacted,r.steps
        FROM pending_action a JOIN runs r ON r.id=a.run_id
        JOIN steps s ON (s.run_id,s.n)=(a.run_id,a.n) WHERE a.id=%s
        FOR UPDATE OF a,r,s""", (aid,)).fetchone()
    if not row:
        raise HTTPException(404)
    rid,n,name,payload,digest,state,expiry,owner,run_state,step_tool,stored,count = row
    details = dict(action_id=str(aid), n=n, tool=name, decision=decision)
    if state != "pending" or run_state != "pending":
        if decision:
            audit(conn,req,actor,rid,"approval_conflict","duplicate",**details)
        return None
    if name == "update_crm" and decision == "approve":
        conn.execute("SELECT version FROM crm WHERE customer_id=%s FOR UPDATE",
                     (stored["customer_id"],))
    expired = conn.execute("SELECT clock_timestamp() >= %s",(expiry,)).fetchone()[0]
    if decision is None and not expired:
        return None
    receipt = None
    reason = ""
    if expired:
        reason = "expired"
    elif (name != step_tool or stored != payload or n != count or owner != "operator"
          or not compare_digest(digest, fingerprint(aid,rid,n,owner,name,payload,expiry))):
        reason = "integrity"
    elif decision == "reject":
        reason = "rejected"
    else:
        args = validate(name,json.dumps(payload))
        if name == "send_email":
            conn.execute("""INSERT INTO mock_outbox
                (action_id,recipient_alias,subject,body_redacted) VALUES (%s,%s,%s,%s)""",
                (aid,args.recipient_alias,args.subject,args.body))
            receipt = Receipt(outbox_id=aid).model_dump(mode="json")
        elif name == "update_crm":
            version = conn.execute("""UPDATE crm SET status=%s,version=version+1,updated_at=now()
                WHERE customer_id=%s AND version=%s RETURNING version""",
                (args.status,args.customer_id,args.expected_version)).fetchone()
            if version:
                receipt = Version(version=version[0]).model_dump()
            else:
                reason = "stale"
        else:
            raise HTTPException(403)
    state = "approved" if receipt else ("expired" if expired else "rejected")
    conn.execute("""UPDATE pending_action SET state=%s,reviewer=%s,decided_at=clock_timestamp(),
                    receipt=%s WHERE id=%s""", (state,None if expired else actor,
                                               Jsonb(receipt) if receipt else None,aid))
    outcome = dict(status="ok",receipt=receipt) if receipt else dict(status="denied",reason=reason)
    conn.execute("UPDATE steps SET outcome=%s WHERE run_id=%s AND n=%s",(Jsonb(outcome),rid,n))
    audit(conn,req,actor,rid,"approval_"+state,reason or state,comment=comment,**details)
    if receipt:
        audit(conn,req,actor,rid,"mock_"+name,"executed",receipt=receipt,**details)
        conn.execute("UPDATE runs SET state='resumable',updated_at=now() WHERE id=%s",(rid,))
    else:
        close_run(conn,req,actor,rid,"cancelled",reason)
        if reason != "rejected":
            return None
    return dict(action_id=str(aid),run_id=str(rid),state=state,receipt=receipt)


def decide(request, aid, data):
    with request.app.state.db.connect() as conn:
        result = resolve(conn,request,aid,data.decision,data.comment)
    if not result:
        raise HTTPException(409)
    return result


def expire(conn, request, rid=None):
    rows = conn.execute("""SELECT id FROM pending_action WHERE state='pending'
           AND expires_at<=now() AND (%s::uuid IS NULL OR run_id=%s) ORDER BY id""",(rid,rid))
    for (aid,) in rows.fetchall():
        resolve(conn,request,aid)


def actions(request, state):
    with request.app.state.db.connect() as conn:
        expire(conn,request)
        return {"actions":[preview(row) for row in conn.execute("""SELECT
            id,run_id,tool,payload,state,expires_at FROM pending_action
            WHERE state=%s ORDER BY created_at DESC LIMIT 50""", (state,))]}
