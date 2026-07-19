# Documentation Map

Use this map to load the smallest context needed for a task. Do not read every document by default.

## Start Here

1. `../README.md`
   - Project purpose, architecture summary, and manual setup sequence.
2. `../AGENTS.md`
   - Current agent rules, security constraints, and repository conventions.
3. `architecture.md`
   - Organization, current evidence planes, activation state, escalation, and runtime boundaries.
4. `status.md`
   - Most recent completed work and exact verification evidence.
5. `baseline.md`
   - Durable framework-independent company-agent runtime, cron, deployment, and verification contracts.
6. `development-workflow.md`
   - Recommended branch, review, development provenance, and promotion workflow for AI-assisted changes.

Read `lesson-learned.md` only when a failure repeats or historical debugging context is needed.
Read `target-architecture.md` when planning the approved future orchestration model and end-to-end task trace. Implemented foundations described there remain inactive until an activation slice updates the current runtime contracts.

## Active Documents

| File | Use When |
|---|---|
| `architecture.md` | Changing team responsibilities, evidence planes, activation state, escalation, or deployment boundaries |
| `architecture.ko.md` | Reviewing the architecture in Korean |
| `baseline.md` | Changing company-agent runtime, Logbook, Registry, telemetry, deployment, or verification contracts |
| `development-workflow.md` | Planning or reviewing branches, development provenance, and human verification for AI-assisted development |
| `status.md` | Checking the latest completed slice and evidence |
| `lesson-learned.md` | Investigating a repeated or environment-specific failure |

## Target Documents

| File | Use When |
|---|---|
| `target-architecture.md` | Planning future Chief of Staff orchestration, end-to-end correlation, Front Desk, managed memory, or activation slices |

## Component Documents

| File | Use When |
|---|---|
| `../core/observability/openclaw-plugin/README.md` | Reviewing thin-observe hooks, privacy behavior, runtime prerequisites, or deferred deployment work |

## Source-of-truth Order

When documentation conflicts, prefer:

1. Source code and executable tests
2. Active contracts in `baseline.md`
3. The latest verified state in `status.md`
4. Historical entries in `lesson-learned.md`

Target documents do not override this order and do not activate runtime behavior.

## Maintenance Rules

- Keep English as the source language for persistent repository documents.
- Maintain Korean only in `../AGENTS.ko.md` and `architecture.ko.md`.
- Keep durable behavior in `baseline.md`, not only in status history.
- Add only real, reproducible failures to `lesson-learned.md`.
- Keep newest status entries at the top and preserve older entries for traceability.
- Label target designs as non-operative until their implementation and verification update the active contracts.
- Prefer short documents and targeted reading over broad context loading.
