---
name: notion-sync
description: Preview and apply conflict-safe curriculum synchronization with Notion.
---

# Notion Curriculum Synchronization

1. Run `python -m core.notion_sync status` and review every classified page.
2. Never apply a plan containing `conflict`, `bootstrap-required`, or `missing-local`.
3. Ask the owner for explicit approval before adding `--apply`.
4. Use `bootstrap --from git` only for initial creation or deliberate Git-authoritative reset.
5. Record counts and paths, never page contents or credentials, in the logbook.
