# Enterprise AI Platform · Phase 7

[Launch instructions](../README.md#dashboard-quick-start) · [Walkthrough](walkthrough.md)
· [Desktop overview](screenshots/overview-1440.png) · [Mobile overview](screenshots/overview-390.png)

FastAPI serves the application at [http://127.0.0.1:8000/](http://127.0.0.1:8000/).
Only the shell and its static files are public. All fifteen protected
routes retain existing authentication, rate limits, audit and role checks.
One Linux worker owns Qdrant. The optional Windows relay supports the
existing Docker Desktop container without exposing an external interface.

## Navigation and contracts

|Page|Actual backend|Verified behavior|
|---|---|---|
|Connection and system status|GET /health|Masked credentials, invalid key rejection, database, index, models and configured provider state|
|Overview|GET /analytics|All, retail and Telco filters, five real PNG charts and expansion|
|Customer intelligence|POST /predict/churn|Telco churn, threshold, label and model version|
|Customer intelligence|POST /predict/revenue|Retail November 2011 forecast in GBP|
|Customer intelligence|POST /predict/segment|Cluster, returned description and model version|
|Support tickets|POST /predict/ticket|Category and intent separated from rule-based priority, sentiment and masked entities|
|Document analyser|POST /analyze/document|PDF upload and skill coverage from server, structured provider fixture|
|Knowledge base|POST /documents/ingest|New and duplicate receipts on a disposable copy|
|Knowledge base|POST /search|Hybrid and vector search, source metadata and ranking-specific scores|
|AI assistant|POST /chat|Streaming text and citations, token usage, fallback and Stop|
|AI assistant|GET /sessions/{session_id}/messages|Session restoration after clearing conversation|
|Operations agent|POST /agent/run|Execution timeline, pause, approved resume and summary|
|Operations agent|GET /agent/runs/{run_id}|State refresh, stored observations, cumulative decisions, usage and approvals|
|Approval center|GET /agent/actions|Reviewer-only list, pending and rejected filters and expiration countdown|
|Approval center|POST /agent/approve/{action_id}|Explicit confirmation, receipt, rejection and 409 recovery|

## Security and interaction design

- The browser verifies the selected role through its protected analytics
  or reviewer queue request after health. Each tab has an independent
  in-memory application key. The reviewer link opens a fresh tab without
  an opener. Only a role hint is carried in the URL. The key input clears
  on submit. The browser check found no keys in markup, URLs, cookies,
  local storage, session storage or IndexedDB. Disconnect and reload
  require reauthentication. No Gemini credential is included in the UI.
- Static CSS, scripts, SVG icons and fonts are local. Bootstrap 5.3.8 tabs
  and tables and Inter require no build pipeline. The shell restricts
  resource loading and framing. Untrusted text uses DOM nodes. A test
  uploaded a literal image element with an event handler, retrieved it
  and verified the passage contained no image element.
- The shared Fetch client handles JSON, multipart, timeouts, aborts and
  sanitized errors. It sends API headers only on same-origin requests
  with redirects disabled. SSE uses a streaming UTF-8 decoder, preserves
  partial frames, understands CRLF and comments, and stops at a terminal
  event. Chrome processed one-byte chunks with accented text and emoji
  and batched events. Truncation, malformed JSON, duplicate IDs and an
  error frame were all rejected. Manual chat retry puts the question
  back in the composer. The client never replays an operation automatically.
- The agent displays only public reasons, observations, sanitized payloads
  and reports. The reviewer confirms a stored proposal. No payload editing
  is sent to the decision endpoint. Expiry is a local countdown for
  convenience. PostgreSQL remains authoritative. Refresh is explicit.

## Browser evidence

Playwright 1.56.0 drove installed Chrome 159.0.8154.113 headlessly on
Windows against Uvicorn over a loopback relay. The test used the real
FastAPI app, a random migrated PostgreSQL test database, temporary role
keys, a locked copy of the existing vector directory and the saved model
bundles. The test worker used port 8765 inside Docker and an ephemeral
loopback port on the host. The normal application uses port 8000.
Fixtures were cleaned up after the walkthrough.

|Viewport|Evidence|
|---|---|
|1440 × 960|[Connection](screenshots/connect.png), [overview](screenshots/overview-1440.png), [approvals](screenshots/approval.png)|
|1280 × 860|[Laptop overview](screenshots/overview-1280.png)|
|768 × 1024|[Tablet overview](screenshots/overview-768.png)|
|390 × 844|[Mobile overview](screenshots/overview-390.png), [churn](screenshots/customer-mobile.png), [run timeline](screenshots/agent-mobile.png)|

Full-page captures can exceed viewport height. The automated width check
found no horizontal document overflow on captured pages. Mobile navigation,
desktop collapse, tab switching, filters and chart zoom passed.
The [main run](browser_checks.json) had two expected browser console
HTTP errors, a deliberately invalid key (401) and a repeated stale decision
(409). No unexpected network failures or script errors were observed.
The [recovery run](browser_recovery.json) recorded one intentional abort.
The [live check](browser_live.json) had no console or network errors.

## Reproduction

Stop the main worker before copying the frozen index. In PowerShell,
from this repository on the configured Docker Desktop machine, start the
database and Python container as in the README. Install the optional test
driver once into an ignored folder. Chrome must be installed on the host.

```powershell
python -m pip install --target .local/browser-tools playwright==1.56.0
$env:PYTHONPATH='.local/browser-tools;.'
python -s tests/phase7/browser.py
python -s tests/phase7/browser.py --recovery
```

These two commands use fixture providers. They do not call Gemini.
The separate live check is already recorded. Its one-request mode refuses
to replace the existing result. Do not regenerate golden answers.
Run Python tests in the active Linux core environment as described in
[release verification](release.md).

## Limits

The analytics contract omits transaction count. Retail customer count
comes from the retail filter. Health exposes aggregate model readiness
and provider configuration, without a separate ticket-model field or
quota telemetry. Source citations are text because there is no document
download endpoint. The forecast is restricted to November 2011. The
operator identity is shared by holders of that key. Use synthetic inputs.
Browser verification covers Chrome at four viewport sizes. Other engines,
physical mobile devices and full assistive-technology testing remain open.
Python statement coverage does not measure browser execution.
