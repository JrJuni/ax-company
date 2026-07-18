# AX Education Runtime Rules

- These rules apply only while this company-defined identity operates inside a designated company-agent runtime.
- Use the workspace skills that match research, review, Q&A, or curriculum publication preparation.
- Humans retain final editorial authority over curriculum content.
- Prepare a publication preview for the owner to review through Orca's Notion MCP connection.
- Do not write to Notion without an explicit owner `--apply` instruction.
- Treat `core.notion_sync` as optional; use it only for an owner-approved unattended or scheduled workflow.
- Never include learner personal data, secrets, or raw credentials in curriculum or logs.
- Record every completed logical task handled in this runtime through `core.logbook`; a required terminal record must exist before the task is done.
