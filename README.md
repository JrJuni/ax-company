# ax-company

This repository is the source of truth for a virtual company that helps organizations adopt AI transformation (AX) and digital transformation (DX) through isolated OpenClaw gateways. It does not contain the OpenClaw runtime. It contains agent workspaces, skills, configuration templates, curriculum outlines, shared logging rules, an optional unattended Notion synchronization adapter, and implemented but inactive coordination and gateway-observability modules.

## Architecture Summary

- Owner (human): Receives scheduled reports and approves matters that AI cannot decide.
- Chief of Staff (`chief-of-staff`): Produces eight-hour activity reports, resolves blocked work, and handles final escalation.
- AX Education Team (`ax-edu`): Verifies research, reviews curriculum quality, and answers learner questions.
- Audit Team (`audit`): Audits runtime task records, vulnerabilities and permissions, and silent failures.
- Rookie (`rookie`, optional): Acts as an isolated observer that evaluates curriculum quality through onboarding Q&A without reading code or internal logs.

Each company-defined agent identity with shared-logbook access records one terminal entry per completed logical task while operating in a designated company-agent runtime. The optional Rookie follows the same boundary through an isolated logging surface. Records trace safe input and output digests and outcomes, not raw transcripts, reasoning, commands, or development-stage work. The logging boundary is independent of the agent framework. Instead of direct communication between agents, the system uses a runtime task-to-audit model in which records are checked against actual outcomes.

The repository now includes typed coordination contracts, a SQLite case/task Registry, and a thin OpenClaw observability plugin. These modules are locally tested but are not referenced by gateway templates or `infra/deploy.sh`, so they do not change current runtime behavior. The approved [target orchestration architecture](docs/target-architecture.md) explains how a future privileged Chief of Staff can use them to correlate owner requests, agent work, delivery attempts, terminal outcomes, and the final owner-facing return. Direct gateway-to-gateway messaging remains disabled.

## Repository Usage

```bash
python -m pytest core/tests/
node --test core/observability/openclaw-plugin/tests/*.test.js
bash -n infra/deploy.sh
```

`infra/deploy.sh` synchronizes agent workspaces into instance-specific OpenClaw directories. The deployment model assigns each agent a separate gateway, state directory, port, Slack app, and OAuth login. Live server behavior has not been verified from this repository. Never commit secrets. Use `infra/.env.example` as the reference for a separate `.env` file.

Do not manually copy or enable the Registry or thin-observe plugin as part of the current deployment procedure. Their runtime paths, credentials, configuration, health checks, and rollback behavior require separate activation slices.

## Notion Publishing

The default workflow keeps Git as the curriculum source of truth and uses the Notion MCP connection available in Orca for supervised reads and writes. The human operator reviews the proposed change in Orca before authorizing a Notion write with an explicit `--apply` instruction. Notion MCP uses the authenticated user's existing Notion permissions; its OAuth state is managed by the client and is not stored in this repository or deployed to OpenClaw gateways.

`core.notion_sync` is retained only as an optional path for a future unattended or scheduled synchronization requirement. It is not required for normal Orca-assisted publishing. If that optional path is enabled, its commands remain preview-only by default:

```bash
python -m core.notion_sync status
python -m core.notion_sync bootstrap --from git
python -m core.notion_sync sync
```

Add `--apply` only after reviewing the proposed operations. Optional automated synchronization is limited to `curriculum/**/*.md` and stops without writing when both Git and Notion changed the same page.

Start with the [documentation map](docs/README.md). See [docs/architecture.md](docs/architecture.md) for the English architecture guide or [docs/architecture.ko.md](docs/architecture.ko.md) for the Korean companion.

Repository operating rules are available in [AGENTS.md](AGENTS.md) and [AGENTS.ko.md](AGENTS.ko.md).

Current runtime references:

- [OpenClaw OpenAI provider and OAuth](https://docs.openclaw.ai/providers/openai)
- [OpenClaw Slack channel](https://docs.openclaw.ai/channels/slack)
- [OpenClaw workspace skills](https://docs.openclaw.ai/skills)
- [Notion MCP overview](https://www.notion.com/help/notion-mcp)
- [Connect a client to Notion MCP](https://developers.notion.com/guides/mcp/get-started-with-mcp)
- [Notion CLI commands](https://developers.notion.com/cli/reference/commands)

## Next Manual Steps

1. Install OpenClaw on the server and complete OpenClaw onboarding with daemon installation. Do not add the runtime to this repository.
2. Install the OpenClaw Slack plugin for each state directory. Create a separate uncommitted `$OPENCLAW_STATE_DIR/.env` for each gateway using `infra/.env.example` as a key reference; include only that gateway's tokens.
3. Create one Slack app for each gateway and add its bot token, app token, and owner target to `.env`.
4. Replace every `<PLACEHOLDER>` in the OpenClaw templates, then run `bash infra/deploy.sh --no-restart` for the initial workspace and config sync.
5. Run `openclaw models auth login --provider openai` separately with each deployed `OPENCLAW_STATE_DIR` and `OPENCLAW_CONFIG_PATH`. Verify available `openai/*` models instead of assuming a model ID, then run `bash infra/deploy.sh` to validate and restart the gateways.
6. Use the existing Orca Notion MCP connection to read the `AX-Company` page and preview the intended curriculum publication. Perform a write only after an explicit `--apply` instruction.
7. Install the official Notion CLI (`ntn`) and configure the optional Notion environment values only if the owner later approves unattended synchronization. Preview every operation before using `--apply`.
