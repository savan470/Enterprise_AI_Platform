"""Store only sanitized chat text. A turn is invisible to memory until committed."""
from uuid import uuid4

from fastapi import HTTPException
from psycopg.types.json import Jsonb

from app.llm.document import masked
from app.rag.chat import safe_input


def summary(previous, messages):
    # Extractive, provider-free memory. Keep questions as topics, never assistant claims.
    fragments = [previous] + [m["content"][:180] for m in messages if m["role"] == "user"]
    return masked(" | ".join(filter(None, fragments))[-1000:])


class Conversations:
    def __init__(self, db):
        self.db = db
        self.active = set()

    def acquire(self, sid):
        # Called on the single event loop before any await.
        if sid in self.active:
            raise HTTPException(409)
        self.active.add(sid)

    def release(self, sid):
        self.active.discard(sid)

    @staticmethod
    def owned(conn, sid, owner):
        if not conn.execute("SELECT 1 FROM sessions WHERE id=%s AND owner=%s",
                            (sid, owner)).fetchone():
            raise HTTPException(404)

    @staticmethod
    def rows(conn, sid, limit, complete_only):
        data = conn.execute("""SELECT seq,role,content_redacted,citations,complete FROM messages
              WHERE session_id=%s AND (complete OR NOT %s) ORDER BY seq DESC LIMIT %s""",
                            (sid, complete_only, limit)).fetchall()
        return [dict(seq=n, role=r, content=t, citations=c, complete=ok)
                for n,r,t,c,ok in reversed(data)]

    def history(self, sid, owner, limit=20):
        with self.db.connect() as conn:
            self.owned(conn, sid, owner)
            return self.rows(conn, sid, limit, False)

    def begin(self, sid, owner, fresh, question):
        with self.db.connect() as conn:
            if fresh:
                conn.execute("INSERT INTO sessions(id,owner,updated_at) VALUES(%s,%s,now())",
                             (sid,owner))
            self.owned(conn,sid,owner)
            recent = self.rows(conn,sid,6,True)
            old = conn.execute("""SELECT text_redacted FROM summaries WHERE session_id=%s
                                ORDER BY through_seq DESC LIMIT 1""",(sid,)).fetchone()
            seq = conn.execute("SELECT coalesce(max(seq),0)+1 FROM messages WHERE session_id=%s",
                               (sid,)).fetchone()[0]
            conn.execute("""INSERT INTO messages(id,session_id,seq,role,content_redacted,citations,complete)
                            VALUES(%s,%s,%s,'user',%s,'[]',false)""",(uuid4(),sid,seq,safe_input(question)))
        return seq, recent, old[0] if old else ""

    def finish(self, sid, seq, answer, citations, complete):
        with self.db.connect() as conn:
            conn.execute("""INSERT INTO messages(id,session_id,seq,role,content_redacted,citations,complete)
                VALUES(%s,%s,%s,'assistant',%s,%s,%s)""",
                         (uuid4(),sid,seq+1,masked(answer),Jsonb(citations),complete))
            conn.execute("UPDATE sessions SET updated_at=now() WHERE id=%s",(sid,))
            if not complete:
                return
            conn.execute("UPDATE messages SET complete=true WHERE session_id=%s AND seq=%s",(sid,seq))
            count = conn.execute("""SELECT count(*) FROM messages WHERE session_id=%s
                                   AND complete AND role='assistant'""",(sid,)).fetchone()[0]
            if count % 4 == 0:
                prior = conn.execute("""SELECT through_seq,text_redacted FROM summaries
                    WHERE session_id=%s ORDER BY through_seq DESC LIMIT 1""",(sid,)).fetchone()
                outside = [m for m in self.rows(conn,sid,14,True)[:-6]
                           if not prior or m["seq"] > prior[0]]
                if outside:
                    conn.execute("INSERT INTO summaries VALUES(%s,%s,%s,now())",
                                 (sid,outside[-1]["seq"],summary(prior[1] if prior else "",outside)))
