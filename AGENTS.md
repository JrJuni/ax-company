# Company-wide Agent Operating Rules

## Runtime Logbook

- `core.logbook` is the audit trail for input, output, and outcomes produced while company-defined agent identities operate in a designated company-agent runtime. It is not a repository development journal.
- A designated company-agent runtime is an operational service, gateway, worker, or scheduled-job environment provisioned to run a company-defined agent identity. The definition is independent of the agent framework.
- The designated operational execution context determines scope. A framework choice, task label, or operator invocation alone does not make work runtime activity.
- A context-neutral integration adapter must not infer runtime designation or write to the runtime logbook on its caller's behalf. When a designated company-agent runtime invokes such an adapter, the runtime caller owns the single terminal log entry.
- Identities with shared-logbook access use `core.logbook`; the isolated Rookie follows the same task-boundary contract through its operator-provided logging surface.
- For identities with shared-logbook access, record one terminal entry for each completed logical runtime task with `core.logbook.logbook.log`.
- Use the fields `ts`, `agent`, `skill`, `task_id`, `action`, `input_digest`, `output_digest`, `status`, and `error`.
- A log entry represents the task boundary and result. Do not record chat turns, hidden reasoning, individual tool calls, shell commands, or intermediate development steps as separate entries.
- Store a reproducible summary or hash in digest fields instead of raw prompts, responses, sensitive source text, or secrets.
- Runtime work that requires a log entry is considered incomplete until its terminal entry is written.
- Development-stage work is always outside the runtime logbook. This includes source-worktree code or documentation edits, local tests, linting, reviews, CI, branch operations, commits, and pull requests performed by Codex, Orca, GitHub coding agents, or other development tools. Use Git, pull-request records, and test evidence for development provenance.
- Logbook tests must use an explicit temporary database or fixture and must not write test or development activity to the company runtime logbook.
- Run cron and scheduled tasks belonging to a designated company-agent runtime through `core/logbook/cron_wrapper.sh` so that the system records task start and completion independently of the agent.

## Coordination and Observability Boundaries

- The runtime logbook, coordination Registry, and gateway telemetry are separate evidence planes. Do not use one as proof of a fact owned by another.
- The logbook records one terminal logical-task outcome. The Registry stores ongoing case and task state. Thin telemetry observes gateway receipt, run completion, and outbound delivery attempts.
- Repository code for `core.coordination` and `core/observability/openclaw-plugin` does not make either capability active. A runtime may rely on them only after explicit configuration, deployment, and runtime verification.
- Current gateways do not use direct agent-to-agent transport and do not have Registry or thin-telemetry access. Runtime agents must not claim dispatch, receipt, execution, delivery, or owner acknowledgement from unavailable evidence.
- Never store raw prompts, responses, Slack identifiers, session keys, message IDs, or error strings in coordination or telemetry records. Use validated opaque identifiers and keyed digests according to the module contract.
- Telemetry is fail-open and observational. A telemetry row is not proof that a logical task succeeded, and a missing row is not by itself proof that the task failed.

## Escalation

- Record the failure cause and retry within a safe scope.
- After two failed retries of the same task, stop retrying and report the task to the Chief of Staff.
- The Chief of Staff first attempts resolution from existing knowledge and logs. Escalate to the owner only when resolution is not possible or requires a human decision about authority, budget, or policy.
- Report suspected security incidents, secret exposure, or possible data corruption to the Chief of Staff before retrying.

## Secrets

- Store API keys, Slack tokens, and credentials only in `.env`. Never commit them.
- OpenAI OAuth credentials belong only in each OpenClaw state directory. Never copy them into this repository or `.env`.
- Never include raw secrets in logs, prompts, or error messages.
- Committable configuration must contain only environment variable names or `<PLACEHOLDER>` values.

## Commit Convention

- Use the subject format `<type>(<scope>): <summary>`.
- Use one of these types: `feat`, `fix`, `docs`, `test`, `refactor`, or `chore`.
- Keep each commit limited to one logical change. Exclude generated artifacts and secrets.
- Example: `feat(logbook): add sqlite activity logging`

## Change Slice Contract

- One implementation request covers one function or one cohesive module.
- Before editing code, state the slice goal, inputs, outputs, side effects, failure behavior, acceptance test, and explicit out-of-scope items.
- If a requested change crosses multiple module responsibilities, divide it into ordered slices and implement only the approved slice.
- Do not include opportunistic refactors, unrelated cleanup, dependency additions, or compatibility layers in a slice.

## Minimal and Readable Implementation

- Prefer the smallest direct implementation that satisfies the approved contract.
- Use clear names and explicit control flow. Do not optimize for fewer lines when it harms readability.
- Extract a helper only when it removes meaningful duplication or makes one responsibility easier to understand and test.
- Do not add an abstraction for a hypothetical future use case.
- Preserve public behavior outside the approved slice.

## Implementation and Human Review Loop

1. Confirm the slice contract and relevant existing behavior.
2. Implement only that slice.
3. Run targeted tests, then the smallest relevant regression gate.
4. Report the exact files and functions changed, commands and results, known risks, and the recommended next slice.
5. Stop for human review. Do not begin the next slice until the owner approves it.

- Do not commit, push, open a pull request, deploy, or perform another external write unless the owner explicitly requests it.
- Preview every Notion synchronization first. Only an explicit `--apply` may write repository curriculum files or Notion pages.
- Address review feedback within the same slice and repeat its verification before requesting approval again.

## Current and Target Documentation

- Treat source code, executable tests, `docs/baseline.md`, and the verified current architecture as descriptions of active behavior.
- Treat documents explicitly labeled as target architecture, roadmap, proposal, or future direction as non-operative design guidance.
- A target document does not activate a runtime capability, permission, schema, transport, or agent responsibility.
- Update active runtime rules and baseline contracts only in the same approved slice that implements and verifies the corresponding behavior.
- In `docs/status.md`, distinguish completed documentation decisions from implemented and operationally verified capabilities.
- When a module exists but is not wired into a runtime, describe it as implemented but inactive in active documents and runtime instructions.

## Language Policy

- English is the source language for repository instructions, architecture, personas, skills, prompts, configuration comments, and curriculum files.
- Keep persistent English source files ASCII-only unless a file format or quoted external value requires otherwise.
- The only maintained Korean companion files are `AGENTS.ko.md` and `docs/architecture.ko.md`.
- Update a Korean companion in the same change whenever the meaning of its English source changes.
