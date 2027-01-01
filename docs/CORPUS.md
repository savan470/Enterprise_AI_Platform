# Synthetic enterprise corpus

All policies and names are fictional. The [Phase 5 report](../reports/retrieval.md) records the generated index and automated checks. Freeze docs/golden.csv before evaluation. Its 20 rows specify authoritative facts, exact filenames and page numbers. Have a human review each fact against the rendered source. Keep question wording, IDs and reference files outside the index.

For each row write a distinct 120–180 word policy with a title, owner, effective date 2026-01-01, scope, a rule preserving the exact fact, an example and an exception path. Put the rule on page 1. For CSV use columns section, owner, effective_date, rule, example. Render actual PDFs via reportlab and DOCX via python-docx. TXT is UTF-8. Use physical pages for PDF and logical pages for other formats, split at explicit page breaks or 30 CSV records. Preserve section and date on all chunks.

Create another 30 distinct sources by crossing IT, HR, Finance, Support and Sales with onboarding checklist, monthly review, role directory, handover guide, quality checklist and operating glossary. Name department-topic.ext in lowercase with hyphens. Cycle pdf, docx, csv, txt in that order across the 30. Include realistic department-specific tasks and codes without duplicating or contradicting the scored facts. Make five handovers long enough for overlap tests. Manifest must show 13 PDF, 13 DOCX, 12 CSV and 12 TXT, 50 unique content hashes, no empty parse and every expected page present.

Separate probes for calibration and safety — locate a handover code, ask for a nonexistent lunar allowance, and place an instruction to ignore policy inside an isolated test fixture. Never tune on golden answers. This controlled set measures retrieval on authored policies only.
