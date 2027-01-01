# Decision log

|ID|Decision|Reason and consequence|
|---|---|---|
|D01|Single process and embedded Qdrant|Low startup overhead. No horizontal scaling or separate index writer.|
|D02|Separate Telco and retail keys|Avoid invented relationships. Demo joins are explicitly synthetic.|
|D03|Custom ReAct with typed actions|One durable pause and no extra graph dependency. Application owns retries and recovery.|
|D04|Local embeddings and Gemini generation|Keep corpus indexing local. Only sanitized excerpts leave the host.|
|D05|Separate CPU and RAGAS locks|Verified imports after PyArrow correction. Evaluation reads JSONL across environments.|
|D06|Sentence-buffered streaming|Citation and PII checks add initial latency. Raw provider tokens stay private.|
|D07|Skill evidence scoring and mock actions|No hiring decision or actual mail delivery.|
|D08|Two local API keys|Demonstrates reviewer separation without enterprise identity management.|

Append UTC date, blocker, options, chosen change, impacted contracts, rollback and proof before deviating.
