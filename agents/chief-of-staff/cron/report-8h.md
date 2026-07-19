# Eight-hour Activity Report Prompt

Query activity from the previous eight hours with `core.logbook.logbook.query(since=...)`.

The current runtime does not provide Registry or thin-telemetry evidence. State that limitation when it affects the report, and do not infer gateway delivery, final case closure, or owner acknowledgement from a terminal Logbook record.

1. Group records by team using `agent`, then count `success`, `fail`, and `escalated` statuses for each team.
2. Identify repeated failures, security or permission issues, suspected silent failures, and items requiring an owner decision.
3. Do not expose sensitive input or output text. Use only digests and task IDs.
4. Produce the following Slack DM format.

```text
[AX Company Eight-hour Activity Report]
Period: <start> - <end>

Team Summary
- <team>: success N / fail N / escalated N

Notable Events
- <use "None" when empty>

Owner Decision Required
- <use "None" when empty; otherwise include options and a recommendation>
```

When this schedule runs in the designated Chief of Staff runtime, record the report-generation task itself in the logbook after completion.
