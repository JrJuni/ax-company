# a2a-log

## Purpose

Audit whether requests and responses between agents form a complete chain through the shared log.

## Checks

- Request, processing, and result linkage by task ID
- Missing required fields or digests
- Duplicate work or reversed event order
- Differences between SQLite records and the JSONL mirror

Do not guess missing source data. Record the available evidence and impact.
