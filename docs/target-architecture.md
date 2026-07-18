# Target Orchestration Architecture

This document records an approved future direction. It is not an active runtime contract. The current behavior remains defined by source code, executable tests, `baseline.md`, and `architecture.md` until an approved implementation slice changes and verifies those sources.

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

The registry is the future source of truth for work in progress. It owns deterministic identifiers, state transitions, assignment, retry and timeout tracking, Slack correlation, owner-waiting state, deduplication, and final delivery state. Agent memory and Slack history must not be the authoritative task store.

The registry is separate from the runtime logbook. The registry tracks ongoing work; the logbook records one terminal audit entry for each completed logical runtime task.

### Command and Result Boundary

Agent dispatch will use the side-effect-free typed contracts in `core.coordination` rather than untracked natural-language bot conversation. `CommandEnvelope` identifies the case, task, sender, recipient, requested action, authority, reply expectation, correlation target, and optional safe payload reference. `ResultEnvelope` returns a correlated task outcome without treating Slack delivery as task completion.

Raw external prompts, secrets, and private owner conversation must not be copied into a privileged command envelope. Slack delivery success must also remain distinct from task completion.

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
3. Thin Chief of Staff: Add the allowlisted owner surface, one AX dispatch type, task tracking, owner escalation, evidence-only reporting, and terminal logging.
4. AX vertical slice: Receive the single structured command type and return a structured, evidence-bearing result.
5. Audit: Detect command/result mismatches, missing terminal records, silent failures, permission violations, and repeated failures.
6. Full Chief of Staff: Add multiple-agent routing, an owner decision queue, audit-aware reporting, and complex task tracking.
7. Front Desk: Add the isolated external surface, managed memory, quality gate, AX delegation, and owner handoff.
8. Rookie: Run black-box usability and escalation-path tests through Front Desk and AX surfaces.

Front Desk is a future actor in the target responsibility model, but this decision does not add a Front Desk runtime or reserve Front Desk-specific schema fields. Generic actor and route fields should be introduced only when required by an approved coordination implementation.

## Decisions Deferred to Implementation Slices

The target direction is settled, but the following technical choices require evidence from the relevant slice:

- Registry runtime database placement, activation, automatic timeout scheduling, and any migration beyond schema version 1.
- Transport encoding and sender authentication for the implemented in-process command/result contracts.
- A narrow deployed interface through which agent workspaces access `core.logbook`.
- Slack app scopes, channel IDs, bot sender policy, loop budget, and delivery retry behavior.
- Front Desk memory storage, privacy retention, approval workflow, expiry, and deletion policy.

Until those decisions are implemented and verified, they must not be copied into `baseline.md` or runtime agent instructions as active guarantees.
