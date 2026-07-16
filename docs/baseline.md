# Verification Baseline

This document records durable runtime contracts and the minimum verification gate. Update it when a public function, schema, wrapper guarantee, or deployment boundary changes.

## Runtime Boundary

- Hermes Agent is installed outside this repository in an instance-specific `HERMES_HOME`.
- This repository contains personas, skills, prompts, configuration templates, curriculum outlines, deployment helpers, and the shared logbook.
- Runtime Python code uses only the standard library.
- Secrets exist only in an uncommitted `.env` file and must not appear in logs, prompts, tests, or committed configuration.

## Logbook Contract

The SQLite schema stores:

```text
ts, agent, skill, task_id, action, input_digest, output_digest,
status(success|fail|escalated), error
```

Public functions:

- `log(agent, skill, task_id, action, ...)` writes one SQLite record and optionally appends the same record to JSONL.
- `query(since, agent=None, status=None)` returns matching records ordered by timestamp and insertion order.
- Invalid statuses raise `ValueError` before a record is written.
- Digest fields contain summaries or hashes, not sensitive source text.

## Scheduled-task Contract

- Scheduled commands run through `core/logbook/cron_wrapper.sh`.
- The wrapper records a start marker before executing the command.
- It records success or failure after the command and preserves the wrapped command's exit code.
- Failure to write a required system record is itself a wrapper failure.

## Deployment Contract

- `infra/deploy.sh` targets `HERMES_HOMES_ROOT` or `~/hermes-homes`.
- It deploys `chief-of-staff`, `ax-edu`, and `audit` homes. The Rookie remains optional and isolated.
- Deployment stops when a configuration template still contains `<PLACEHOLDER>`.
- Agent files are copied into the target home and the resolved template becomes `config.yaml`.
- Gateway restart is requested only when the Hermes CLI is available.
- Verification must not install or start Hermes, create a Slack app, or make external network calls.

## Current Verification Gate

Run from the repository root:

```bash
python -m pytest core/tests/ -q
bash -n infra/deploy.sh
bash -n core/logbook/cron_wrapper.sh
git diff --check
```

Current baseline on 2026-07-16:

```text
pytest: 4 passed
deploy.sh syntax: passed
cron_wrapper.sh syntax: passed
local Markdown links: passed
non-ASCII content: AGENTS.ko.md and docs/architecture.ko.md only
```

## Privacy and Scope

- Verification is local and read-only with respect to Hermes, Slack, and external services.
- Tests may write only temporary files and ignored caches.
- Never print or mirror real API keys, Slack tokens, credentials, or sensitive task input.
