# ax-company

This repository is the source of truth for a virtual company that helps organizations adopt AI transformation (AX) and digital transformation (DX) through a Hermes Agent multi-agent system. It does not contain the Hermes runtime itself. It contains agent personas, skills, configuration templates, curriculum outlines, and shared logging rules.

## Architecture Summary

- Owner (human): Receives scheduled reports and approves matters that AI cannot decide.
- Chief of Staff (`chief-of-staff`): Produces eight-hour activity reports, resolves blocked work, and handles final escalation.
- AX Education Team (`ax-edu`): Verifies research, reviews curriculum quality, and answers learner questions.
- Audit Team (`audit`): Audits agent-to-agent logs, vulnerabilities and permissions, and silent failures.
- Rookie (`rookie`, optional): Acts as an isolated observer that evaluates curriculum quality through onboarding Q&A without reading code or internal logs.

Every agent records its work in the SQLite logbook and, optionally, a JSONL mirror. Instead of direct communication between subagents, the system uses a `write-then-audit` model in which the shared log is audited after each task.

## Repository Usage

```bash
python -m pytest core/tests/
bash -n infra/deploy.sh
```

`infra/deploy.sh` is a deployment helper that synchronizes repository agent files and configuration templates into an instance-specific `HERMES_HOME`. Never commit secrets. Use `infra/.env.example` as the reference for a separate `.env` file.

Start with the [documentation map](docs/README.md). See [docs/architecture.md](docs/architecture.md) for the English architecture guide or [docs/architecture.ko.md](docs/architecture.ko.md) for the Korean companion.

Repository operating rules are available in [AGENTS.md](AGENTS.md) and [AGENTS.ko.md](AGENTS.ko.md).

## Next Manual Steps

1. Install Hermes Agent on the server. Do not add the runtime to this repository.
2. Create an uncommitted `.env` file using `infra/.env.example` as a reference.
3. Create the Slack app and add the required tokens and target channel or DM identifiers to `.env`.
4. Replace every `<PLACEHOLDER>` in the configuration templates with deployment values, then run `bash infra/deploy.sh`.
