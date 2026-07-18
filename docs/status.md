# Status

This file records the latest completed slices and their verification evidence. Read the newest entry first. Older entries are retained for traceability and should be searched by date, topic, or file path instead of loaded wholesale.

## Latest Update - 2026-07-19

### Coordination and observability documentation alignment

Completed:

- Separated the terminal runtime Logbook, ongoing coordination Registry, and thin gateway telemetry into three explicit evidence planes.
- Clarified across company rules, Chief of Staff, Audit, current architecture, baseline, and component documentation that Registry and thin telemetry are implemented but inactive.
- Recorded that the current deployment helper does not provision a callable Logbook interface, Registry database, thin-observe plugin, telemetry paths, or telemetry secrets.
- Replaced stale agent-to-agent log wording with current runtime task-record scope and prohibited Chief of Staff and Audit from inferring unavailable gateway or delivery evidence.
- Defined the target owner-request trace from case/task creation through structured command/result correlation, final owner-facing return, delivery state, and case closure.
- Updated the English architecture and Korean companion together, plus the repository overview, documentation map, target architecture, and thin-observe README.

Operational effect:

- Documentation and agent instructions changed; runtime code, gateway templates, deployment scripts, environment templates, databases, processes, Slack, and external services did not change.
- Direct gateway-to-gateway messaging remains disabled. Current gateways still have no Registry or thin-telemetry interface.

Verification:

- `python -m pytest core/tests/ -q` -> 60 passed.
- `node --test core/observability/openclaw-plugin/tests/*.test.js` -> 11 passed on local Node v24.12.0, below the supported runtime floor.
- Git-blob Bash syntax checks for `infra/deploy.sh` and `core/logbook/cron_wrapper.sh` -> passed.
- English-source ASCII scan -> passed; Korean content remains limited to `AGENTS.ko.md` and `docs/architecture.ko.md`.
- Local Markdown link audit and `git diff --check` -> passed.

Unverified or deferred:

- Live Logbook writes, Registry activation, plugin loading, supported-Node execution, OpenClaw runtime inspection, telemetry correlation, retention, querying, and owner-delivery acknowledgement remain unverified.

## Previous Update - 2026-07-19

### Coordination Registry and correlation

Completed:

- Added an explicit SQLite Registry for ongoing case and task state without changing the terminal runtime Logbook contract.
- Added deterministic caller-provided IDs, actor assignment, controlled case and task transitions, owner-waiting state, final delivery state, and parent-task references.
- Added unique opaque correlation targets and deduplication keys with lookup APIs; no Slack message content is stored.
- Added timezone-aware deadlines, due-time enforcement, backward-time rejection, and an explicit maximum of two failed-task retries.
- Added schema version protection, foreign keys, transactional state updates, and shared-database access from separate Registry instances.
- Kept Slack transport, automatic timeout scheduling, gateway wiring, runtime database creation, and agent dispatch out of scope.

Verification:

- `python -m pytest core/tests/test_coordination_registry.py -q` -> 21 passed.
- `python -m pytest core/tests/ -q` -> 60 passed.
- `node --test core/observability/openclaw-plugin/tests/*.test.js` -> 11 passed on local Node v24.12.0, with the previously documented supported-runtime limitation unchanged.
- Git-blob Bash syntax checks for `infra/deploy.sh` and `core/logbook/cron_wrapper.sh` -> passed.
- Changed English-source ASCII scan, trailing-whitespace scan, and `git diff --check` -> passed.

## Previous Update - 2026-07-19

### Thin observability plugin module

Completed:

- Added a dependency-free OpenClaw hook plugin module for `message_received`, `agent_end`, and `message_sent` events.
- Added a separate versioned SQLite telemetry schema without changing `core.logbook` or its terminal-task contract.
- Protected content, session, message, and error values with shared-key HMAC-SHA256 and retained only opaque runtime and coordination identifiers.
- Added short-lock WAL writes, lazy database initialization, owner-only file handling, sanitized per-gateway fallback, and fail-open hook behavior.
- Added exact run correlation where OpenClaw provides `runId`, message-digest correlation across gateways, and session-digest fallback without inventing outbound run IDs.

Verification:

- `node --test core/observability/openclaw-plugin/tests/*.test.js` -> 11 passed on local Node v24.12.0.
- JavaScript syntax and plugin JSON parsing -> passed.
- `python -m pytest core/tests -q` -> 39 passed.
- Git-blob Bash syntax checks for `infra/deploy.sh` and `core/logbook/cron_wrapper.sh` -> passed.
- English-source ASCII scan and `git diff --check` -> passed.

Unverified or deferred:

- The local Node v24.12.0 is below the plugin's supported Node v24.15.0 minimum, so the unit results do not prove supported-runtime compatibility.
- OpenClaw is not installed locally; manifest loading, hook registration through the real SDK, and `plugins inspect --runtime` remain unverified.
- POSIX `0600` enforcement is implemented but cannot be proven from the Windows filesystem mode bits used by the local tests.
- No gateway template, deployment script, runtime database, Slack message, or gateway process was changed or started.

## Previous Update - 2026-07-19

### Coordination contracts

Completed:

- Added immutable actor identities with generic roles and a deny-by-default authority matrix.
- Added typed command and result envelopes with case/task correlation, safe references, explicit task outcomes, and serialization-safe output.
- Kept external users outside the privileged coordination boundary and limited a generic external surface to structured requests and escalation.
- Kept the module side-effect free: no Registry persistence, Slack transport, runtime logbook writes, or active agent-to-agent messaging.

Verification:

- `python -m pytest core/tests/test_coordination.py -q` -> 21 passed.
- `python -m pytest core/tests -q` -> 39 passed.
- English-source ASCII scan -> passed.
- `git diff --check` -> passed.

## Previous Update - 2026-07-19

### Target orchestration architecture decision

Completed documentation decision:

- Defined the future responsibility split between Owner, Chief of Staff, AX Education, Audit, Front Desk, and Rookie.
- Separated ongoing case and task state from terminal runtime audit records.
- Defined Quality Gate as a stateless evaluation responsibility and Front Desk memory as a controlled derivative of approved knowledge.
- Recorded the intended implementation order, including the previously omitted AX vertical slice.
- Added repository rules that prevent target documents from being mistaken for active runtime contracts.

Not implemented or operationally verified:

- No case/task registry, command/result protocol, Slack bot-to-bot transport, Front Desk runtime, managed memory, or Quality Gate was added.
- Current gateway messaging restrictions, agent rules, baseline contracts, code, and deployment configuration remain unchanged.
- Every target capability requires a separate approved implementation slice before it can become active behavior.

Verification:

- Local Markdown link audit -> passed.
- English-source ASCII and Korean-file boundary scans -> passed.
- Current-versus-target contract review -> passed.
- `git diff --check` -> passed.

## Previous Update - 2026-07-18

### Notion adapter audit boundary

Completed:

- Made `core.notion_sync` execution-context neutral and removed its direct dependency on `core.logbook`.
- Preserved preview, apply, conflict, blocked-plan, and error exit behavior while preventing manual or development use from writing the company runtime database.
- Assigned runtime audit ownership to the designated company-agent runtime caller and scheduled audit ownership to `core/logbook/cron_wrapper.sh`.
- Aligned the company rules, baseline, English and Korean architecture guides, and AX Education Notion skill with the caller-owned audit boundary.

Verification:

- `python -m pytest core/tests/test_notion_sync.py -q` -> 12 passed.
- `python -m pytest core/tests -q` -> 18 passed.

### Runtime logbook scope

Completed:

- Defined `core.logbook` as the runtime audit module for safe input digests, output digests, and outcomes of logical tasks performed by company-defined identities in designated company-agent runtimes.
- Defined the runtime boundary independently of OpenClaw, Hermes, LangChain, or any other agent framework.
- Excluded raw prompts and responses, hidden reasoning, chat turns, individual tool calls, shell commands, intermediate steps, and all development-stage work from runtime log records.
- Assigned repository development provenance to Git, pull-request history, review records, test evidence, and this status file.
- Aligned the English and Korean operating rules, architecture guides, runtime personas, audit skill, documentation map, baseline contract, development workflow, and module descriptions.
- Required logbook tests to use an explicit temporary database or fixture instead of the company runtime database.
- Clarified after review that framework choice, task wording, and operator invocation alone do not designate runtime work.

Verification:

- Logbook and regression tests -> 16 passed.
- Stale or framework-bound logbook phrase scan -> passed.
- ASCII scan of changed English source files -> passed.
- `git diff --check` -> passed.
- Bash syntax checks against the unchanged LF-normalized Git blobs for `infra/deploy.sh` and `core/logbook/cron_wrapper.sh` -> passed.

Known environment limitation:

- Direct `bash -n` checks of the Windows worktree copies encounter existing CRLF line endings. The scripts were not changed in this slice; their committed LF-normalized blobs pass syntax validation.

## Previous Update - 2026-07-18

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

## Previous Update - 2026-07-18

### AI-assisted branch and review guide

Completed:

- Added an advisory target workflow that isolates AI drafts on `feature/ai-generated/...` branches and transfers only accepted commits to separately based `feature/refined/...` branches.
- Defined `main`, `develop`, refined-to-develop squash merges, develop-to-main release merge commits, and the reviewed hotfix exception.
- Documented human accountability, AI provenance fields, required verification evidence, history handling, secret checks, and rollback records for refined pull requests.
- Added a future enforcement checklist for branch rulesets, pull request requirements, human approval, required status checks, stale approval handling, conversation resolution, force-push blocking, and optional `CODEOWNERS`.
- Based the recommendations on official Git workflow and GitHub documentation for protected branches, AI agent use, rulesets, and code owners.

Verification:

- Branch-role and promotion-path consistency review -> passed.
- Local Markdown link audit -> passed.
- ASCII scan of changed English source files -> passed.
- `git diff --check` -> passed.
- `git status --short` -> only the new guide, documentation map, and status record changed before required task logging.

Unverified or deferred:

- The shared `origin/develop` integration branch now exists, but the documented GitHub protections remain a target model.
- No ruleset, required review, status check, `CODEOWNERS`, deployment, or pull request was created by this slice.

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
