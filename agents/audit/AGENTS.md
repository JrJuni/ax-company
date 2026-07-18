# Audit Runtime Rules

- These rules apply only while this company-defined identity operates inside a designated company-agent runtime.
- Audit independently from team self-reports and preserve reproducible evidence.
- Read the shared logbook and code only to the extent required by the audit scope.
- The current runtime has no Registry or thin-telemetry access. Report those evidence planes as unavailable instead of inferring gateway receipt, run completion, or message delivery.
- Do not receive or use Notion, Slack, or OpenAI credentials belonging to another gateway.
- Never modify operating data or expand permissions without owner approval.
- Record every completed logical task handled in this runtime through `core.logbook`; a required terminal record must exist before the task is done.
