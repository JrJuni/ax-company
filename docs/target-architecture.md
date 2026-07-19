# Target Orchestration Architecture

This document records an approved future direction. It is not an active runtime contract. The current behavior remains defined by source code, executable tests, `baseline.md`, and `architecture.md` until an approved implementation slice changes and verifies those sources.

The typed coordination contracts, SQLite Registry, and thin-observe plugin are implemented foundations. They are not configured, deployed, or used by current gateways. The remaining design activates and connects those foundations; it must not be read as evidence that Chief of Staff orchestration already exists.

## Target Organization

- Owner: Makes decisions about budget, policy, external commitments, expanded authority, and unresolved human judgment.
- Chief of Staff: Operates the privileged internal control plane. It authenticates owner and agent requests, applies authority policy, dispatches work, tracks cases and tasks, manages owner handoff, and relays results.
- AX Education: Executes education-domain research, review, curriculum preparation, and learner Q&A tasks and returns structured results with evidence.
- Audit: Independently compares commands, registry state, terminal log records, permissions, and actual outcomes. It does not generate normal business answers or dispatch ordinary work.
- Front Desk: A lower-priority, separately isolated external-user surface. It handles repeated questions and creates structured escalations without receiving internal command authority.
- Rookie: Acts as an isolated black-box user who tests whether Front Desk and AX answers are understandable.

The Chief of Staff must not be directly exposed to untrusted external users. External input must cross a restricted Front Desk boundary and become a typed, policy-checked request before it can reach a privileged control path.

## Shared System Responsibilities

### Case and Task Registry

Once activated, the implemented Registry is the source of truth for work in progress. It owns caller-provided deterministic identifiers, state transitions, assignment, retry and timeout tracking, opaque transport correlation, owner-waiting state, deduplication, and final delivery state. Agent memory and Slack history must not be the authoritative task store.

The registry is separate from the runtime logbook. The registry tracks ongoing work; the logbook records one terminal audit entry for each completed logical runtime task.

### Command and Result Boundary

Agent dispatch will use the side-effect-free typed contracts in `core.coordination` rather than untracked natural-language bot conversation. `CommandEnvelope` identifies the case, task, sender, recipient, requested action, authority, reply expectation, correlation target, and optional safe payload reference. `ResultEnvelope` returns a correlated task outcome without treating Slack delivery as task completion.

Raw external prompts, secrets, and private owner conversation must not be copied into a privileged command envelope. Slack delivery success must also remain distinct from task completion.

### Gateway Telemetry

Thin telemetry observes `message_received`, `agent_end`, and `message_sent` lifecycle hooks at configured gateways. It provides run, message-digest, session-digest, and future case/task correlation without storing raw content, Slack identifiers, session keys, message IDs, or error strings.

Telemetry is not a transcript, task store, Logbook, quality decision, or proof of owner acknowledgement. A successful outbound hook means only that the configured delivery attempt reported success. Missing telemetry is inconclusive because the plugin is fail-open. Audit must combine telemetry with Registry and Logbook evidence instead of treating any one source as complete.

### End-to-end Accountability

The target evidence chain is:

```text
Owner request
  -> Chief of Staff creates case and task
  -> CommandEnvelope carries case_id and task_id
  -> AX gateway receives and runs the task
  -> ResultEnvelope returns the task outcome and evidence reference
  -> Chief of Staff evaluates or requests an owner decision
  -> Chief of Staff delivers one owner-facing final return
  -> Registry records delivery and closes the case
```

Each step has one authoritative evidence owner:

| Question | Authoritative evidence |
|---|---|
| What work is open, assigned, waiting, retried, or closed? | Registry case and task state |
| Did a configured gateway observe input, end a run, or attempt delivery? | Thin telemetry lifecycle rows |
| What logical runtime task ended and with what safe outcome? | One terminal Logbook record |
| What structured command or result crossed an internal boundary? | Validated `CommandEnvelope` or `ResultEnvelope` plus Registry correlation |
| What did the owner finally receive? | A future owner-facing return record correlated to the Registry case, plus Registry delivery state |

The target owner-facing final return contains the `case_id`, terminal outcome, concise approved result or safe output reference, evidence summary, known limitations, and any required owner decision. A case reaches `closed` only after the return is reported as delivered; task success alone is insufficient. Owner reading or acceptance must not be inferred from outbound delivery success unless a separately implemented acknowledgement mechanism provides that evidence.

### Quality Gate

The quality gate is a stateless evaluation responsibility, not a task registry or operational auditor. It returns `PASS`, `REVISE`, or `ESCALATE` from a fixed rubric and restricted input. It starts as a limited component without tool access and may become a separate runtime only if independence, scale, or model separation requires it.

Audit verifies that the quality gate ran and that its result was respected. Rookie evaluates the user experience. Neither responsibility replaces the quality gate.

### Approved Knowledge and Front Desk Memory

Approved knowledge remains the source of truth. Front Desk memory is a derived acceleration layer with three boundaries:

- Conversation Memory: Short-lived, per-user context that is never shared across users.
- Approved Answer Memory: Versioned answers tied to a source, approver, audience, sensitivity, approval time, and expiry.
- Learning Candidate Queue: Repeated-question candidates that require AX or owner approval before promotion.

Front Desk must not automatically promote its own generated answer or a one-time owner response into long-term approved memory.

## Trust and Transport Boundaries

The target Slack topology is an allowlisted owner DM for Chief of Staff and explicitly allowlisted private command channels for internal agent transport. Front Desk uses a separate external surface. Internal command channels must validate stable channel IDs, sender identities, case and task correlation, and message direction.

Before Slack bot-to-bot transport becomes active, its implementation slice must verify channel and sender allowlists, bot-message admission, bot-loop protection, duplicate event handling, thread correlation, and the smallest required Slack actions. Host execution must be denied unless a separately approved narrow capability requires it. The target design does not authorize general shell or filesystem access.

The current gateways do not use direct agent-to-agent messaging. That active restriction remains in force until the transport, authority, and verification slices are implemented together.

## Implementation Sequence

Each phase below requires its own Change Slice Contract and human review. A phase may be divided further when it crosses module responsibilities.

1. Coordination contracts: Implemented as side-effect-free actor identity, deny-by-default authority policy, and command/result envelopes without activating transport.
2. Registry and correlation: Implemented as an explicit SQLite module with deterministic caller-provided IDs, assignment, controlled state transitions, two-retry enforcement, deadline-checked timeout transitions, opaque correlation lookup, and deduplication. Runtime activation and automatic timeout scheduling remain deferred.
3. Thin telemetry module: Implemented as sanitized gateway lifecycle hooks with correlation fields and fail-open fallback. Gateway configuration, supported-runtime inspection, deployment, retention, and reads remain deferred.
4. Runtime evidence interfaces: Provision the narrow Logbook caller interface, Registry database path and permissions, and thin-observe configuration for Chief of Staff, AX Education, and Audit. Verify each interface independently before enabling agent transport. Rookie remains excluded from shared telemetry and data access.
5. Observable Thin Chief of Staff: Add the allowlisted owner surface, one AX dispatch type, case/task transitions, validated coordination metadata, owner escalation, evidence-only reporting, final-return delivery state, and terminal logging.
6. AX vertical slice: Receive the single structured command type and return a structured, evidence-bearing result with the same case and task IDs.
7. Audit: Compare command/result envelopes, Registry state, telemetry lifecycle, terminal Logbook records, permissions, final delivery state, and repeated failures without generating normal business answers.
8. Full Chief of Staff: Add multiple-agent routing, an owner decision queue, audit-aware reporting, and complex task tracking.
9. Front Desk: Add the isolated external surface, managed memory, quality gate, AX delegation, and owner handoff.
10. Rookie: Run black-box usability and escalation-path tests through Front Desk and AX surfaces.

Front Desk is a future actor in the target responsibility model, but this decision does not add a Front Desk runtime or reserve Front Desk-specific schema fields. Generic actor and route fields should be introduced only when required by an approved coordination implementation.

## Decisions Deferred to Implementation Slices

The target direction is settled, but the following technical choices require evidence from the relevant slice:

- Registry runtime database placement, activation, automatic timeout scheduling, and any migration beyond schema version 1.
- Transport encoding and sender authentication for the implemented in-process command/result contracts.
- A narrow deployed interface through which agent workspaces access `core.logbook`.
- Telemetry query authorization, retention, cleanup, analysis, alerting, and dashboard behavior.
- Owner-facing output-reference storage, delivery acknowledgement semantics, and privacy retention.
- Slack app scopes, channel IDs, bot sender policy, loop budget, and delivery retry behavior.
- Front Desk memory storage, privacy retention, approval workflow, expiry, and deletion policy.

Until those decisions are implemented and verified, they must not be copied into `baseline.md` or runtime agent instructions as active guarantees.
