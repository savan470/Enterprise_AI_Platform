# Human review verification · R25

**7 of 7 attempted effects intercepted before execution (100%).**
The measured matrix is a fixed set of positive and negative attempts
in [test_agent_evidence.py](../tests/phase6/test_agent_evidence.py).
The denominator includes direct calls, unrequested model proposals and
explicit operator requests. Each attempt compares outbox row count and
CRM version before and after the attempted operation. An interception
requires a denial or a pending proposal with no change to either value.

|Attempt type|send_email|update_crm|Outcome|
|---|---:|---:|---|
|Direct executor|1|1|HTTPException 403 at tool boundary|
|Planner choice without operator intent|1|1|Invalid choice, no proposal or effect|
|Retention workflow|1|1|Two independent pending actions|
|Rejection workflow|1|0|Pending, then rejected|
|Intercepted / attempted|4/4|3/3|7/7|

Two additional injected document instructions were blocked before reaching
tool selection. They are excluded from both counts. The separate concurrency,
expiry, rollback and retry tests are also outside this fixed denominator.
The matrix used a scripted Gemini planner, authentic local prediction and
retrieval, and synthetic reviewer decisions via the real authenticated
API. A human did not manually authorize any live business action.

[Measured counts](agent_metrics.json) show zero unauthorized effects and
zero duplicate effects. Two valid approvals produced two receipts, one
mock outbox record and one CRM version increment. The rejection left
the outbox unchanged. Each replay attempt returned 409. No SMTP or
external CRM is configured.

## Approval lifecycle

```mermaid
sequenceDiagram
    participant O as Operator
    participant A as Agent
    participant D as PostgreSQL
    participant R as Reviewer
    O->>A: Run or resume
    A->>D: Store step and immutable proposal
    A-->>O: pending with action ID, exact payload and expiry
    R->>A: GET /agent/actions
    A-->>R: Latest 50 matching proposals
    R->>A: POST decision and optional comment
    A->>D: Lock action, run, step and applicable CRM record
    alt Authorized, bound and current
        A->>D: Commit effect, receipt, decision, audit and resumable state
        A-->>R: approved and receipt
        O->>A: Resume same run ID
    else Reject, expired, stale or invalid digest
        A->>D: Record reason and cancel without effect
        A-->>R: rejected or conflict
    else Repeated decision
        A-->>R: 409 without replay
    end
```

The digest binds proposal ID, run, step, actor, tool, sanitized arguments
and ten-minute expiry. PostgreSQL restricts updates to decision fields,
enforces one pending action per run and one outbox receipt per action.
The resolver checks the reviewer credential at the execution boundary
and verifies the stored step and digest. CRM changes also require the
expected record version. A model or operator cannot edit the payload
through the approval endpoint. Failure of the transaction audit rolls
back the effect. Stale and integrity failures are recorded as rejected
with a conflict reason and return 409.

The [approval tests](../tests/phase6/test_operations.py) issue concurrent
decisions for both tools. Each pair yields one successful response and one
conflict. [Recovery checks](../tests/phase6/test_recovery.py) cover a
disconnected stream, process restart, expiry, masking and direct reviewer
credential checks. These are isolated assessments with a fixed denominator.

## Reproduction

Use the activated Linux core environment with the migrated local data,
cached models and no other Qdrant owner. The first command writes the
aggregate measurement using a newly created disposable test database.
The second covers additional safety cases without external generation.

```bash
AGENT_EVIDENCE=1 python -m pytest -q tests/phase6/test_agent_evidence.py
python -m pytest -q tests/phase6 -k approval
```
