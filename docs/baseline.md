# Verification Baseline

This document records durable runtime contracts and the minimum verification gate. Update it when a public function, schema, wrapper guarantee, or deployment boundary changes.

## Runtime Boundary

- OpenClaw is installed outside this repository. The deployment model assigns each agent an isolated state directory, workspace, gateway port, Slack app, and OpenAI OAuth login; live server state is not inferred from repository configuration.
- This repository contains personas, skills, prompts, configuration templates, curriculum outlines, deployment helpers, the shared Logbook, a coordination Registry, and a thin gateway-observability plugin.
- Runtime Python code uses only the standard library.
- Secrets exist only in an uncommitted `.env` file and must not appear in logs, prompts, tests, or committed configuration.
- OpenAI OAuth credentials remain in OpenClaw state directories and are never deployed from this repository.
- Notion MCP OAuth state remains in the connected client. The default supervised workflow does not deploy a Notion token to an OpenClaw gateway.

## Logbook Contract

The logbook is a runtime audit module for tracing the input boundary, output boundary, and outcome of work performed by company-defined agent identities in a designated company-agent runtime. It is not a transcript recorder or a repository development journal.

- A designated company-agent runtime is an operational service, gateway, worker, or scheduled-job environment provisioned to run a company-defined agent identity. The contract does not depend on OpenClaw, Hermes, LangChain, or any other agent framework.
- Runtime designation is an explicit deployment or operations decision. A process does not enter scope merely because an operator invokes it, an agent performs it, or a task is labeled as runtime work.
- One terminal record represents one completed logical runtime task.
- `input_digest` and `output_digest` store a reproducible summary or hash of the task boundaries. They do not store raw prompts, responses, hidden reasoning, secrets, or sensitive source text.
- Chat turns, individual tool calls, shell commands, and intermediate steps are not separate logbook records.
- The contract applies to company-defined agent identities operating inside designated company-agent runtimes and to their scheduled tasks wrapped by `core/logbook/cron_wrapper.sh`.
- Identities with shared-logbook access use `core.logbook`. Rookie follows the same logical-task boundary through an operator-provided isolated logging surface and does not receive shared-database credentials.
- All development-stage work is excluded, including source-worktree maintenance, local verification, reviews, CI, branch operations, commits, and pull requests performed by coding agents or developer tools. Git, pull-request records, and test evidence track that work.
- `AX_LOGBOOK_DB` selects a database path; it does not designate a runtime or change this scope boundary.
- `log()` is a low-level writer and does not detect execution context. Callers outside a designated company-agent runtime must not write to the company runtime database.
- Tests of this module use an explicit temporary database or fixture and never use the company runtime database.

The SQLite schema stores:

```text
ts, agent, skill, task_id, action, input_digest, output_digest,
status(success|fail|escalated), error
```

Public functions:

- `log(agent, skill, task_id, action, ...)` writes one company-agent runtime record and optionally appends the same record to JSONL.
- `query(since, agent=None, status=None)` returns matching records ordered by timestamp and insertion order.
- Invalid statuses raise `ValueError` before a record is written.
- Digest fields contain summaries or hashes, not raw runtime input or output.

## Coordination Contract

`core.coordination` provides typed boundaries and an explicit SQLite Registry for future company-agent coordination. It does not send Slack messages, write the runtime logbook, or activate agent-to-agent transport. No current gateway opens or depends on the Registry.

- `ActorIdentity` combines a stable actor ID with one generic `ActorRole`.
- `is_authorized(sender, authority, recipient)` applies a fixed deny-by-default role, authority, and recipient matrix.
- `CommandEnvelope` carries case and task IDs, sender, recipient, action, authority, reply expectation, correlation target, and an optional safe payload reference.
- `ResultEnvelope` carries the corresponding result authority and task outcome separately from transport delivery state.
- Contract objects are immutable and expose `to_dict()` values containing only serialization-safe primitives.
- Structurally invalid envelopes raise `ContractError`; disallowed routes raise `AuthorizationError`.
- External users have no direct authority at the internal coordination boundary. A separately isolated external surface may only request work or escalate to Chief of Staff and receive relayed results.
- `CoordinationRegistry(db_path)` requires an explicit persistent filesystem path and never selects a database from environment state.
- Callers provide deterministic case and task IDs. The Registry stores assignment, timezone-aware deadlines, opaque correlation targets, and unique deduplication keys without storing Slack message content.
- Cases use the controlled path from `received` through triage, agent or owner waiting, evaluation, delivery, and a terminal outcome. Tasks use controlled create, dispatch, running, outcome, timeout, and cancellation states.
- `assign_case()` and `assign_task()` update non-terminal ownership. ID, correlation, and deduplication lookups return the current record.
- `transition_case()` and `transition_task()` reject disallowed transitions, timestamps that move backward, and timeout before a stored deadline. Records without a deadline cannot time out.
- `retry_task()` is the only path from a failed task back to `dispatched` and permits at most two retries.
- SQLite schema version 1 uses foreign keys, unique ID/correlation/deduplication constraints, a five-second busy timeout, and immediate write transactions for state changes.
- Registry records are ongoing operational state and remain separate from terminal `core.logbook` audit records.
- Slack transport, automatic timeout scheduling, runtime database deployment, and gateway activation remain outside this contract.

## Thin Telemetry Contract

`core/observability/openclaw-plugin` is a hook-only OpenClaw plugin that observes gateway lifecycle events without changing message behavior or writing `core.logbook`.

- The plugin handles `message_received`, `agent_end`, and `message_sent` and writes one row per observed hook payload. Split outbound payloads remain separate rows.
- SQLite schema version 1 stores `ts`, `event_type`, `agent`, `outcome`, `run_id`, `session_digest`, `trace_id`, `message_digest`, `case_id`, `task_id`, `content_digest`, `duration_ms`, and `error_digest`.
- Raw message content, final assistant text, session keys, message IDs, and error strings are never stored. Sensitive values use HMAC-SHA256 with `AX_TELEMETRY_DIGEST_KEY`.
- The digest key must contain at least 32 characters and remain only in trusted gateway runtime environments. Participating gateways require the same key for correlatable digests.
- `agent`, `dbPath`, and `fallbackPath` are explicit plugin configuration. Database and fallback paths must be absolute, and each gateway requires its own fallback path.
- Where OpenClaw supplies `runId`, inbound and agent-end events can correlate exactly. Outbound correlation may use message or session digests; session correlation cannot fully distinguish concurrent turns, and the plugin never invents a run ID.
- Validated `metadata.axCoordination` may supply `case_id` and `task_id`. Without future transport metadata, those fields remain null.
- Unknown assistant message shapes produce a fixed warning and a null content digest without serializing the unknown value.
- SQLite uses WAL, `synchronous=NORMAL`, a 250 ms busy timeout, and lazy initialization. New database and fallback files are restricted to owner access where the host supports POSIX mode bits. Hook failures do not propagate to message handling; database failure uses a sanitized per-gateway fallback when possible.
- The supported runtime is Node 22.22.3+ or Node 24.15+ with OpenClaw 2026.6.6+.
- Telemetry is observational. It does not prove logical-task success, final delivery acknowledgement, Registry closure, or owner acceptance and does not replace the terminal Logbook entry.
- Query APIs, retention, cleanup, analysis, alerting, dashboards, tool hooks, gateway configuration, deployment, and restart are outside this contract.
- No current template loads the plugin and `infra/deploy.sh` does not copy it. The module is implemented but inactive.

## Scheduled-task Contract

- Scheduled commands run through `core/logbook/cron_wrapper.sh`.
- The wrapper records a start marker before executing the command.
- It records success or failure after the command and preserves the wrapped command's exit code.
- Failure to write a required system record is itself a wrapper failure.

## Deployment Contract

- `infra/deploy.sh` targets `OPENCLAW_HOMES_ROOT` and `OPENCLAW_WORKSPACES_ROOT`, with defaults under the user's home directory.
- It deploys isolated `chief-of-staff`, `ax-edu`, and `audit` gateways. `--include-rookie` adds the optional isolated Rookie.
- Deployment stops when a configuration template still contains `<PLACEHOLDER>`.
- Repository-owned agent files are copied into the target workspace. Runtime state and OAuth credentials are not overwritten.
- Each template becomes the instance's `openclaw.json`, is validated, and its gateway is restarted.
- `--no-restart` supports the first sync before manual OAuth; a later normal deployment restarts the gateway.
- Deployment requires an existing OpenClaw CLI. It does not install OpenClaw, perform OAuth, create Slack apps, or configure Notion.
- Deployment does not copy `core` modules, provision a callable Logbook interface, create a Registry database, load thin-observe, or create telemetry secrets and paths.

## Notion Publishing Contract

- Git is the source of truth for `curriculum/**/*.md`.
- The default path uses Orca's authenticated Notion MCP connection for supervised reads and writes.
- AX Education prepares a publication preview; the owner reviews it and must provide an explicit `--apply` instruction before a Notion write.
- Client-managed Notion OAuth state is never committed, logged, copied into `.env`, or deployed to an OpenClaw gateway.

## Optional Unattended Synchronization Contract

- `core.notion_sync` is retained but is not required for normal Orca-assisted publishing. Enable it only after the owner approves an unattended or scheduled use case.
- The adapter is execution-context neutral. It never imports or calls `core.logbook` and does not decide whether its invocation is runtime work.
- When a designated company-agent runtime invokes the adapter, that runtime caller records the logical task outcome. Scheduled invocations use `core/logbook/cron_wrapper.sh`; supervised manual use relies on Git and Notion history.
- Only `curriculum/**/*.md` participates in optional automated synchronization.
- `curriculum/notion-map.json` tracks local paths and Notion page IDs. Ignored runtime state tracks the last local and remote SHA-256 hashes.
- `status`, `bootstrap --from git`, and `sync` are preview-only unless `--apply` is present.
- Git-only changes push, Notion-only changes pull, and concurrent changes stop as conflicts without writes.
- Missing local files and unmapped pages stop normal synchronization. Remote page deletion is never automatic.
- The adapter invokes the official `ntn pages get/create/edit` commands and contains no custom Markdown converter.
- Optional automation credentials may be provided only to the AX Education environment.

## Current Verification Gate

Run from the repository root:

```bash
python -m pytest core/tests/ -q
node --test core/observability/openclaw-plugin/tests/*.test.js
bash -n infra/deploy.sh
bash -n core/logbook/cron_wrapper.sh
git diff --check
```

Current baseline on 2026-07-19:

```text
pytest: 60 passed
thin-observe node tests: 11 passed on Node v24.12.0 below the supported runtime floor
deploy.sh syntax: passed
cron_wrapper.sh syntax: passed
local Markdown links: passed
non-ASCII content: AGENTS.ko.md and docs/architecture.ko.md only
```

## Privacy and Scope

- Verification is local and read-only with respect to OpenClaw, Slack, Notion, and external services.
- Tests may write only temporary files and ignored caches.
- Never print or mirror real API keys, Slack tokens, credentials, or sensitive task input.
