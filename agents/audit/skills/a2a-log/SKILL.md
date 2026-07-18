---
name: a2a-log
description: Audit task chains and consistency across the shared SQLite and JSONL logs.
---

# Agent Runtime Task Log Audit

Check input-digest, output-digest, and outcome linkage by task ID; required fields; duplicate or reversed system events; and SQLite versus JSONL consistency. Treat one terminal record as one logical task handled in a designated company-agent runtime and cron start markers as system records. Do not expect raw transcripts, reasoning, tool calls, commands, or development steps, and do not guess missing data. Record the evidence and impact.
