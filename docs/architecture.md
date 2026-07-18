# ax-company Architecture

## Organization and Responsibilities

The owner is a human who receives scheduled reports and approval requests through Slack DM. The Chief of Staff runs in an isolated OpenClaw gateway and aggregates the shared logs of the AX Education Team and Audit Team every eight hours. The AX Education Team handles research verification, curriculum quality review, learner Q&A, and preparation of curriculum publication previews. The owner uses Orca's Notion MCP connection for supervised Notion writes. The Audit Team independently checks log completeness, vulnerabilities and permissions, and silent failures.

The Rookie is an optional isolated observer. It does not access repository code or internal `logs/`. It creates questions from approved curriculum material and sends them to the AX Education Team Q&A surface.

## Runtime Task-to-audit Flow

```text
Runtime agent task -> input/output digest + outcome -> SQLite + JSONL
          |                                               |
          +----------------> Chief of Staff <-------------+--> Audit Team
                                      |
                         Eight-hour Slack DM / approval request
                                      |
                                Owner (human)
```

The gateways do not use direct agent-to-agent messaging. Each completed logical runtime task writes one terminal record containing safe input and output digests and its outcome, and the Audit Team compares that record with the actual outcome. The logbook does not capture raw prompts or responses, hidden reasoning, each chat turn, each tool call, or each shell command. Scheduled runtime work runs through a wrapper that also records start and completion so that missing self-reports can be detected.

Repository development is a separate evidence domain. Source-worktree edits, tests, reviews, branches, commits, and pull requests are tracked through Git, pull-request history, and verification results, not the company runtime logbook. Logbook tests use temporary databases and do not write to the company runtime database.

## Escalation Path

A team may retry the same task at most twice within a safe scope. If the task still fails, the team reports the task ID, attempted actions, error, and required help to the Chief of Staff. The Chief of Staff tries to resolve the issue from existing knowledge and logs. Only decisions involving budget, policy, external commitments, expanded authority, or otherwise unresolved human judgment are sent to the owner with options and a recommendation.

## Runtime and Deployment Boundary

OpenClaw is installed separately and is not part of this repository. Chief of Staff, AX Education, and Audit each use an isolated state directory, workspace, gateway port, Slack app, and OpenAI OAuth login. The optional Rookie uses a fourth isolated instance. `infra/deploy.sh` copies repository-owned workspace files and configuration templates to `~/openclaw-workspaces/<name>/` and `~/openclaw-homes/<name>/`. It never installs OpenClaw or performs OAuth.

All active gateways run on one server and write to the same company logbook. OpenAI OAuth credentials remain inside each state directory and are never deployed from the repository.

## Curriculum and Notion

Git is the source of truth for `curriculum/**/*.md`. The default publication path is supervised: AX Education prepares the proposed curriculum change, the owner reviews it in Orca, and Orca's authenticated Notion MCP connection reads or writes the target page. Every write requires an explicit `--apply` instruction. The Notion MCP OAuth state belongs to the client and is never committed to this repository or deployed to an OpenClaw gateway.

`core.notion_sync` is a deferred optional adapter for a future unattended or scheduled requirement. If enabled, its tracked mapping contains local paths and Notion page IDs, ignored runtime state stores the last synchronized hashes, and a preview classifies each page as unchanged, Git-only, Notion-only, or conflicting. Conflicts stop without changing either side. Optional automation credentials may be provided only to the AX Education environment; Chief of Staff, Rookie, and Audit do not receive them.

## Documentation Language Policy

English is the source language for all repository documentation and runtime instructions. The only maintained Korean companions are `AGENTS.ko.md` and `docs/architecture.ko.md`. When an English source changes meaning, update its Korean companion in the same change.

## Documentation Hierarchy

Use `docs/README.md` to load the smallest context needed for a task. When documents conflict, prefer source code and executable tests, then `docs/baseline.md`, the latest entry in `docs/status.md`, and finally historical entries in `docs/lesson-learned.md`.

Keep durable contracts in the baseline, exact recent verification evidence in status, and only real reproducible failures in the append-only lessons log. Product-specific documents from other repositories are not part of this architecture unless their behavior is implemented here.
