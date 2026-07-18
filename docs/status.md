# Status

This file records the latest completed slices and their verification evidence. Read the newest entry first. Older entries are retained for traceability and should be searched by date, topic, or file path instead of loaded wholesale.

## Latest Update - 2026-07-18

### Supervised Notion publishing through Orca MCP

Completed:

- Made Git the explicit source of truth for curriculum files and Orca's authenticated Notion MCP connection the default supervised publication path.
- Kept `core.notion_sync` as a deferred optional adapter for a future owner-approved unattended or scheduled workflow.
- Removed Notion CLI and internal-connection setup from the required OpenClaw deployment path.
- Clarified that client-managed Notion OAuth state is not stored in the repository or deployed to OpenClaw gateways.
- Updated AX Education guidance to prepare publication previews and require an explicit owner `--apply` instruction before any Notion write.

Connectivity evidence:

- The current Orca session authenticated to the owner's Notion workspace.
- Notion MCP fetched the provided `AX-Company` page and its child `AX` resources database, including the database schema and views.
- The connected tool reported page create and update capabilities as available.

Repository verification:

- `python -m pytest core/tests/ -q` -> 16 passed.
- Git Bash syntax checks for `infra/deploy.sh` and `core/logbook/cron_wrapper.sh` -> passed.
- Local Markdown link audit -> passed.
- English-source ASCII policy scan -> passed.
- `git diff --check` -> passed.

Unverified or deferred:

- No Notion write was performed because no explicit `--apply` instruction was given.
- Page-specific write permission remains to be proven by a reversible owner-approved edit.
- The optional `ntn` synchronization path remains locally tested but has not been executed against Notion.

## Previous Update - 2026-07-17

### OpenClaw runtime and Notion curriculum synchronization

Completed:

- Replaced the active Hermes runtime contract with isolated OpenClaw gateways for Chief of Staff, AX Education, and Audit, plus an optional Rookie gateway.
- Converted flat skill files to OpenClaw workspace `SKILL.md` directories with frontmatter.
- Added instance-specific OpenClaw JSON5 templates, Slack SecretRefs, workspace deployment, config validation, and gateway restart behavior.
- Added preview-first Git-to-Notion bootstrap and conflict-safe bidirectional curriculum synchronization through the official `ntn` CLI.
- Kept OpenAI OAuth credentials in per-instance runtime state and Notion credentials limited to AX Education.

Verification:

- `python -m pytest core/tests/ -q` -> 16 passed.
- Git Bash syntax checks for `infra/deploy.sh` and `core/logbook/cron_wrapper.sh` -> passed.
- External OpenClaw, Slack, OAuth, and Notion operations were not executed.

Unverified or deferred:

- Real OpenClaw configuration validation requires resolved templates and an installed CLI.
- Each Slack app, OpenAI OAuth login, and the Notion internal connection require manual setup.
- First Notion bootstrap remains preview-only until the owner explicitly applies it.

## Earlier Update - 2026-07-16

### English-first documentation and human review workflow

Completed:

- Converted repository instructions, architecture, personas, skills, prompts, curriculum outlines, and configuration comments to English.
- Added complete Korean companions at `AGENTS.ko.md` and `docs/architecture.ko.md`.
- Established English as the source language and limited maintained Korean content to those two companions.
- Added a smallest-context documentation map, runtime verification baseline, newest-first status log, and append-only lessons log.
- Adopted function-or-module-sized implementation slices with explicit contracts, targeted verification, and a mandatory human review stop before the next slice.
- Required explicit owner authorization before commits, pushes, pull requests, deployments, or other external writes.
- Updated local documentation links and source-of-truth ordering.

Verification:

- `python -m pytest core/tests/ -q` -> 4 passed.
- Git Bash syntax checks for `infra/deploy.sh` and `core/logbook/cron_wrapper.sh` -> passed.
- Local Markdown link audit -> passed.
- Repository Korean-text scan outside the two companion files -> no matches.
- `git diff --check` -> passed.

Unverified or deferred:

- The then-current Hermes installation and runtime behavior were not tested.
- Slack integration was not created or tested.
- Configuration templates still require deployment values.

## Initial Scaffold - 2026-07-16

Completed:

- Added the company agent structure, shared SQLite and JSONL logbook, cron wrapper, deployment templates, curriculum outlines, and architecture guide.
- Added round-trip, filtering, JSONL mirror, and invalid-status tests for the logbook.

Verification:

- Logbook tests -> 4 passed.
- Shell syntax checks -> passed with Git Bash.
