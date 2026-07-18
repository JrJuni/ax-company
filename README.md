# ax-company

This repository is the source of truth for a virtual company that helps organizations adopt AI transformation (AX) and digital transformation (DX) through isolated OpenClaw gateways. It does not contain the OpenClaw runtime. It contains agent workspaces, skills, configuration templates, curriculum outlines, Notion synchronization code, and shared logging rules.

## Architecture Summary

- Owner (human): Receives scheduled reports and approves matters that AI cannot decide.
- Chief of Staff (`chief-of-staff`): Produces eight-hour activity reports, resolves blocked work, and handles final escalation.
- AX Education Team (`ax-edu`): Verifies research, reviews curriculum quality, and answers learner questions.
- Audit Team (`audit`): Audits agent-to-agent logs, vulnerabilities and permissions, and silent failures.
- Rookie (`rookie`, optional): Acts as an isolated observer that evaluates curriculum quality through onboarding Q&A without reading code or internal logs.

Each company agent runtime records one terminal entry per completed logical task in the SQLite logbook and, optionally, a JSONL mirror. The entry traces safe input and output digests and the outcome, not raw transcripts, reasoning, commands, or source-worktree development. Instead of direct communication between agents, the system uses a runtime task-to-audit model in which the shared log is checked against actual outcomes.

## Repository Usage

```bash
python -m pytest core/tests/
bash -n infra/deploy.sh
```

`infra/deploy.sh` synchronizes agent workspaces into instance-specific OpenClaw directories. Each active agent uses a separate gateway, state directory, port, Slack app, and OAuth login. Never commit secrets. Use `infra/.env.example` as the reference for a separate `.env` file.

Curriculum synchronization is preview-only by default:

```bash
python -m core.notion_sync status
python -m core.notion_sync bootstrap --from git
python -m core.notion_sync sync
```

Add `--apply` only after reviewing the proposed operations. Synchronization is limited to `curriculum/**/*.md` and stops without writing when both Git and Notion changed the same page.

Start with the [documentation map](docs/README.md). See [docs/architecture.md](docs/architecture.md) for the English architecture guide or [docs/architecture.ko.md](docs/architecture.ko.md) for the Korean companion.

Repository operating rules are available in [AGENTS.md](AGENTS.md) and [AGENTS.ko.md](AGENTS.ko.md).

Current runtime references:

- [OpenClaw OpenAI provider and OAuth](https://docs.openclaw.ai/providers/openai)
- [OpenClaw Slack channel](https://docs.openclaw.ai/channels/slack)
- [OpenClaw workspace skills](https://docs.openclaw.ai/skills)
- [Notion CLI commands](https://developers.notion.com/cli/reference/commands)
- [Notion internal connections](https://developers.notion.com/guides/get-started/internal-connections)

## Next Manual Steps

1. Install OpenClaw and the official Notion CLI (`ntn`) on the server, then complete OpenClaw onboarding with daemon installation. Do not add either runtime to this repository.
2. Install the OpenClaw Slack plugin for each state directory. Create a separate uncommitted `$OPENCLAW_STATE_DIR/.env` for each gateway using `infra/.env.example` as a key reference; include only that gateway's tokens.
3. Create one Slack app for each gateway and add its bot token, app token, and owner target to `.env`.
4. Create a Notion internal connection with read, insert, and update content capabilities. Connect only the curriculum root page and set its token and page ID in `.env`.
5. Replace every `<PLACEHOLDER>` in the OpenClaw templates, then run `bash infra/deploy.sh --no-restart` for the initial workspace and config sync.
6. Run `openclaw models auth login --provider openai` separately with each deployed `OPENCLAW_STATE_DIR` and `OPENCLAW_CONFIG_PATH`. Verify available `openai/*` models instead of assuming a model ID, then run `bash infra/deploy.sh` to validate and restart the gateways.
7. Preview `python -m core.notion_sync bootstrap --from git`, then repeat with `--apply` to create the initial Notion pages.
