# ax-company Architecture

## Organization and Responsibilities

The owner is a human who receives scheduled reports and approval requests through Slack DM. The Chief of Staff is the main Hermes orchestrator and aggregates the shared logs of the AX Education Team and Audit Team every eight hours. The AX Education Team handles research verification, quality review of human-authored curriculum, and learner Q&A. The Audit Team independently checks log completeness, vulnerabilities and permissions, and silent failures.

The Rookie is an optional isolated observer. It does not access repository code or internal `logs/`. It creates questions from approved curriculum material and sends them to the AX Education Team Q&A surface.

## Write-then-audit Flow

```text
Team work -> SQLite log + JSONL mirror -> Audit Team review
    |                                      |
    +--------------> Chief of Staff <------+
                           |
              Eight-hour Slack DM / approval request
                           |
                     Owner (human)
```

Hermes subagents do not communicate directly. Every task is first written with the shared schema, and the Audit Team compares the record with the actual outcome. Scheduled work runs through a wrapper that records start and completion so that missing self-reports can be detected.

## Escalation Path

A team may retry the same task at most twice within a safe scope. If the task still fails, the team reports the task ID, attempted actions, error, and required help to the Chief of Staff. The Chief of Staff tries to resolve the issue from existing knowledge and logs. Only decisions involving budget, policy, external commitments, expanded authority, or otherwise unresolved human judgment are sent to the owner with options and a recommendation.

## Runtime and Deployment Boundary

The Hermes runtime is installed separately in an instance-specific `HERMES_HOME` on the server. It is not part of this repository. `infra/deploy.sh` copies `agents/` content and `infra/homes/` templates to `~/hermes-homes/<name>/` by default and requests a gateway restart when the Hermes CLI is available. Model identifiers, gateway values, and tokens are configured only in the deployment environment.

## Documentation Language Policy

English is the source language for all repository documentation and runtime instructions. The only maintained Korean companions are `AGENTS.ko.md` and `docs/architecture.ko.md`. When an English source changes meaning, update its Korean companion in the same change.

## Documentation Hierarchy

Use `docs/README.md` to load the smallest context needed for a task. When documents conflict, prefer source code and executable tests, then `docs/baseline.md`, the latest entry in `docs/status.md`, and finally historical entries in `docs/lesson-learned.md`.

Keep durable contracts in the baseline, exact recent verification evidence in status, and only real reproducible failures in the append-only lessons log. Product-specific documents from other repositories are not part of this architecture unless their behavior is implemented here.
