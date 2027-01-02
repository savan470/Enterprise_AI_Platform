# Phase 7 browser walkthrough

Start the application using the [two-terminal instructions](../README.md#dashboard-quick-start).
Open [http://127.0.0.1:8000/](http://127.0.0.1:8000/). Use synthetic or sanitized
inputs. The steps below distinguish the recorded isolated verification
from actions that would consume free quota or change the shared demo data.

1. **Connect.** Choose Operator, enter its application key and connect.
   An invalid key returned 401 and the corrected login succeeded. Open
   System status for the last verified health data. The [connection
   screen](screenshots/connect.png) contains no saved credentials.
2. **Overview.** The snapshot returned 11,415 customers including 4,372
   retail customers, £8,911,407.90 gross sales, 24,274 tickets and 1,470
   employees. All five charts loaded. Retail showed one chart and Telco
   three. Expand a chart, view its original size and close it with Escape.
3. **Customer intelligence.** Use the verified examples. The saved models
   returned 28.33% churn for telco:demo, below 50%, and £458.71 forecast
   for retail:12347 in November 2011. Its [segment](screenshots/customer.png)
   was cluster 1, recent frequent buyers with high spend.
4. **Support tickets.** Choose the urgent example and analyze. The
   [result](screenshots/tickets.png) showed masked person data, model
   classification and separately identified rules.
5. **Document analyser.** Use the synthetic partial-match PDF and add
   Python, FastAPI, PostgreSQL and Docker. The [browser result](screenshots/document.png)
   was 75/100 with Docker missing. A structured provider fixture supplied
   the proposed evidence. The real backend validated it and calculated
   the score. A normal submission uses Gemini. Review manually.
6. **Knowledge base.** Search for IT-HAN-100 handover. [Hybrid results](screenshots/search.png)
   returned the IT handover guide. The disposable worker also tested
   indexing a TXT file twice, duplicate detection and safe rendering in
   vector results. Do not ingest demonstration files into the frozen index.
7. **AI assistant.** A separate real free-tier Chrome run asked “What is
   the IT shift handover code?” and displayed the following response.

   > The service operations handover code is IT-HAN-100. [Source: it-handover-guide.txt, Page 1]

   [Live screenshot](screenshots/assistant-live.png) · [Fixture screenshot](screenshots/assistant.png).
   One reconciled call used 793 input and 30 output tokens, USD 0.00.
   The session ID restored the same citation after New conversation.
   Another isolated recovery test returned exactly “I don't have information
   on that” for the lunar allowance question. Stop interrupted a subsequent
   request. Retry restored the question without automatic resubmission.
8. **Operations agent.** Select CRM follow-up and start. In the recorded
   test a scripted planner chose the actual local churn model and proposed
   a versioned CRM change. Review the [pending timeline](screenshots/agent-pending.png).
   The normal app uses Gemini for selection. It never auto-approves.
9. **Approval center.** In a separate tab choose Reviewer and authenticate
   independently. Check the exact arguments, action ID and remaining time
   in [the confirmation dialog](screenshots/approval.png). The test issued
   a double click and received one version increment from 0 to 1. A second
   reviewer tab submitted its stale decision, received 409 and refreshed
   to an empty pending queue. In the operator tab Refresh status exposed
   Resume execution. The original run [completed](screenshots/agent-complete.png).
10. **Rejection and logout.** The reviewer rejected a separate mock email.
    The operator saw cancelled without a resume control. The rejected
    filter showed the stored decision. Database checks found one rejection
    and zero outbox records. The test used isolated records, with no external
    delivery. Disconnect and refresh returned to the connection screen.

Screenshots use disposable identifiers and contain no keys. The scripted
planner's usage counters are fixtures. Only the separately identified
live chat is Phase 7 provider usage. For a demo without provider quota,
show the labelled recorded evidence and real local search and predictions.

## Next gate

Review and integrate Phase 7 before Phase 8. Remaining release work
includes verifying the frozen 20-case checkpoint and approved judge quota,
the separate RAGAS assessment, final protected-route and release evidence,
repository history and rehearsal. R14 remains partial. No Phase 8
evaluation was run here.
