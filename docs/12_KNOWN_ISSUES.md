# Risks and known issues

|Trigger|Action|Impact to disclose|
|---|---|---|
|No Gemini quota or unavailable model|Check configured model and rate card during setup. Keep retrieval and typed errors working.|No live analysis, generation, agent planning or judge credit until retried.|
|CPU benchmark still running at integration freeze|Use validated baseline and log unfinished folds.|DistilBERT superiority and full neural CV unproven.|
|Dataset or model host unavailable|Use verified cache, otherwise labelled synthetic fixtures for smoke tests.|No real-source metrics from substitute rows.|
|No ticket priority or sentiment labels|Use rules and independent fixture checks.|No learned priority or sentiment benchmark.|
|Limited synthetic corpus|Audit reference facts and include separate negative probes.|Results cannot establish enterprise reliability.|
|Local single worker restarts|Reload manifests and sessions. In-memory limits reset.|No distributed enforcement.|
|No GitHub access|Maintain branches and local commit history and prepare PR summaries.|Actual PR requirement remains open.|

Track new issues with affected ID, reproduction steps, severity, workaround and close evidence.
