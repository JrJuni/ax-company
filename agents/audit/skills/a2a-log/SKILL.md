---
name: a2a-log
description: Audit runtime task-record consistency across the shared SQLite and JSONL logs.
---

# Runtime Task Record Audit

Check input-digest, output-digest, and outcome linkage by task ID; required fields; duplicate or reversed system events; and SQLite versus JSONL consistency. Treat one terminal record as one logical task handled in a designated company-agent runtime and cron start markers as system records. Do not expect raw transcripts, reasoning, tool calls, commands, or development steps, and do not guess missing data. Record the evidence and impact.

This current skill does not audit direct agent-to-agent transport, Registry state, or thin telemetry because those evidence sources are not connected to the Audit runtime.
