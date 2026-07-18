# Thin Observe OpenClaw Plugin

This hook-only plugin records sanitized evidence that an OpenClaw gateway received a message, ended an agent run, or attempted an outbound delivery. It does not query telemetry, change message behavior, call tools, or write `core.logbook`.

The plugin is implemented and locally tested but inactive. No current OpenClaw template loads it, `infra/deploy.sh` does not copy it, and no repository deployment step creates its database, fallback file, or digest key.

## Runtime Boundary

```text
Process: OpenClaw gateway
Owner: operator-managed hosted runtime
Entrypoint: index.js through the OpenClaw plugin loader
Inputs: message_received, agent_end, and message_sent hook events
Outputs: shared SQLite telemetry or a per-gateway sanitized fallback
Required env: AX_TELEMETRY_DIGEST_KEY
Health gate: openclaw plugins inspect thin-observe --runtime --json
Failure gate: hook errors do not propagate; fixed warnings identify fallback or drop
```

The runtime must use Node 22.22.3+ or Node 24.15+ and OpenClaw 2026.6.6+. The digest key must contain at least 32 characters and must be the same across participating gateways so HMAC digests remain correlatable. Keep the key only in each gateway's trusted runtime environment.

Plugin config requires:

- `agent`: Fixed company-agent identifier for this gateway.
- `dbPath`: Absolute path to the shared telemetry SQLite database.
- `fallbackPath`: Absolute path to a fallback JSONL file unique to this gateway.

The plugin opens the database only when the first observed event arrives. It never stores raw message content, session keys, message IDs, or error strings. `case_id` and `task_id` remain null unless a future transport provides validated `metadata.axCoordination` values.

## Evidence Boundary

| Evidence | What it can show | What it cannot show |
|---|---|---|
| `message_received` | A configured gateway observed an inbound hook event | That a logical task was accepted or completed |
| `agent_end` | A run ended, its hook outcome, and its duration | That the answer was delivered or approved |
| `message_sent` | An outbound payload reported success or failure | That the user read, accepted, or acted on it |

Where OpenClaw provides `runId`, inbound and agent-end rows can correlate exactly. Outbound rows may use a shared message digest or session digest when no run ID exists. Session correlation does not fully distinguish concurrent turns, and the plugin never invents a run ID. A telemetry row does not replace Registry state or the one terminal logical-task entry in `core.logbook`.

Validated future `case_id` and `task_id` metadata can connect telemetry to coordination records. Until a transport propagates those values, the plugin cannot provide an end-to-end owner-request trace.

## Local Verification

```bash
node --test core/observability/openclaw-plugin/tests/*.test.js
```

Real plugin loading and gateway behavior require a supported Node version and an installed OpenClaw runtime. Gateway configuration, deployment, restart, telemetry reads, retention, alerting, and automatic cleanup belong to later slices.
