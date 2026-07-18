---
name: notion-sync
description: Prepare supervised Notion publication previews and use optional unattended synchronization only when approved.
---

# Notion Curriculum Publishing

1. Treat Git as the source of truth for `curriculum/**/*.md`.
2. Prepare a concise publication preview with target paths and intended effects for the owner.
3. The default write path is the owner's authenticated Orca Notion MCP connection.
4. Never write to Notion without an explicit owner `--apply` instruction.
5. Use `core.notion_sync` only for an owner-approved unattended or scheduled workflow.
6. For optional synchronization, run `python -m core.notion_sync status`, reject plans containing `conflict`, `bootstrap-required`, or `missing-local`, and preview before `--apply`.
7. Use `bootstrap --from git` only for initial creation or a deliberate Git-authoritative reset.
8. When optional synchronization runs in a designated AX Education runtime, record counts and paths, never page contents, OAuth state, or credentials, in the runtime logbook. The default supervised Orca MCP path uses Git and Notion history instead of `core.logbook`.
