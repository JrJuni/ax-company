import { createHmac } from "node:crypto";
import {
  appendFileSync,
  chmodSync,
  closeSync,
  existsSync,
  mkdirSync,
  openSync,
} from "node:fs";
import { dirname, isAbsolute } from "node:path";
import { DatabaseSync } from "node:sqlite";


export const DIGEST_KEY_ENV = "AX_TELEMETRY_DIGEST_KEY";
export const SCHEMA_VERSION = 1;
export const SQLITE_BUSY_TIMEOUT_MS = 250;

const EVENT_TYPES = new Set(["message_received", "agent_end", "message_sent"]);
const OUTCOMES = new Set(["observed", "success", "fail"]);

const SCHEMA_SQL = `
  CREATE TABLE IF NOT EXISTS telemetry_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    event_type TEXT NOT NULL CHECK (
      event_type IN ('message_received', 'agent_end', 'message_sent')
    ),
    agent TEXT NOT NULL,
    outcome TEXT NOT NULL CHECK (outcome IN ('observed', 'success', 'fail')),
    run_id TEXT,
    session_digest TEXT,
    trace_id TEXT,
    message_digest TEXT,
    case_id TEXT,
    task_id TEXT,
    content_digest TEXT,
    duration_ms INTEGER CHECK (duration_ms IS NULL OR duration_ms >= 0),
    error_digest TEXT
  ) STRICT;
  CREATE INDEX IF NOT EXISTS idx_telemetry_events_ts
    ON telemetry_events (ts, id);
  CREATE INDEX IF NOT EXISTS idx_telemetry_events_run_id
    ON telemetry_events (run_id);
  CREATE INDEX IF NOT EXISTS idx_telemetry_events_session_digest
    ON telemetry_events (session_digest);
  CREATE INDEX IF NOT EXISTS idx_telemetry_events_message_digest
    ON telemetry_events (message_digest);
  CREATE INDEX IF NOT EXISTS idx_telemetry_events_case_task
    ON telemetry_events (case_id, task_id);
`;

const INSERT_SQL = `
  INSERT INTO telemetry_events (
    ts, event_type, agent, outcome, run_id, session_digest, trace_id,
    message_digest, case_id, task_id, content_digest, duration_ms, error_digest
  ) VALUES (
    :ts, :event_type, :agent, :outcome, :run_id, :session_digest, :trace_id,
    :message_digest, :case_id, :task_id, :content_digest, :duration_ms,
    :error_digest
  )
`;


function requiredText(label, value) {
  if (typeof value !== "string" || value.trim() === "") {
    throw new Error(`${label} must be a non-empty string`);
  }
  return value;
}


function optionalText(value) {
  return typeof value === "string" && value !== "" ? value : null;
}


function requireAbsolutePath(label, value) {
  requiredText(label, value);
  if (!isAbsolute(value)) {
    throw new Error(`${label} must be an absolute path`);
  }
  return value;
}


function normalizeDuration(value) {
  return Number.isFinite(value) && value >= 0 ? Math.trunc(value) : null;
}


function safeTimestamp(value, now) {
  if (Number.isFinite(value)) {
    return new Date(value).toISOString();
  }
  return now().toISOString();
}


function coordinationIds(metadata) {
  const value = metadata?.axCoordination;
  if (!value || typeof value !== "object") {
    return { case_id: null, task_id: null };
  }
  const safeId = (candidate) =>
    typeof candidate === "string" && /^[A-Za-z0-9._:-]{1,128}$/.test(candidate)
      ? candidate
      : null;
  return {
    case_id: safeId(value.caseId),
    task_id: safeId(value.taskId),
  };
}


function baseEvent(eventType, outcome, event, context, digest, now) {
  const ids = coordinationIds(event?.metadata);
  return {
    ts: safeTimestamp(event?.timestamp, now),
    event_type: eventType,
    agent: null,
    outcome,
    run_id: optionalText(event?.runId) ?? optionalText(context?.runId),
    session_digest: digest(optionalText(event?.sessionKey) ?? optionalText(context?.sessionKey)),
    trace_id: optionalText(event?.traceId) ?? optionalText(context?.traceId),
    message_digest: digest(optionalText(event?.messageId) ?? optionalText(context?.messageId)),
    case_id: ids.case_id,
    task_id: ids.task_id,
    content_digest: null,
    duration_ms: null,
    error_digest: null,
  };
}


export function extractLastAssistantText(messages, warn = () => {}) {
  if (!Array.isArray(messages)) {
    warn("[thin-observe] unknown assistant message shape; content digest omitted");
    return null;
  }
  for (let index = messages.length - 1; index >= 0; index -= 1) {
    const message = messages[index];
    if (!message || typeof message !== "object" || message.role !== "assistant") {
      continue;
    }
    if (typeof message.content === "string") {
      return message.content;
    }
    if (Array.isArray(message.content)) {
      const texts = message.content
        .filter(
          (block) =>
            block &&
            typeof block === "object" &&
            block.type === "text" &&
            typeof block.text === "string",
        )
        .map((block) => block.text);
      if (texts.length > 0) {
        return texts.join("\n");
      }
    }
    warn("[thin-observe] unknown assistant message shape; content digest omitted");
    return null;
  }
  warn("[thin-observe] assistant message not found; content digest omitted");
  return null;
}


export function mapMessageReceived(event, context, digest, _warn, now = () => new Date()) {
  const row = baseEvent("message_received", "observed", event, context, digest, now);
  row.content_digest = digest(optionalText(event?.content));
  return row;
}


export function mapAgentEnd(event, context, digest, warn, now = () => new Date()) {
  const row = baseEvent(
    "agent_end",
    event?.success === true ? "success" : "fail",
    event,
    context,
    digest,
    now,
  );
  row.content_digest = digest(extractLastAssistantText(event?.messages, warn));
  row.duration_ms = normalizeDuration(event?.durationMs);
  row.error_digest = digest(optionalText(event?.error));
  return row;
}


export function mapMessageSent(event, context, digest, _warn, now = () => new Date()) {
  const row = baseEvent(
    "message_sent",
    event?.success === true ? "success" : "fail",
    event,
    context,
    digest,
    now,
  );
  row.content_digest = digest(optionalText(event?.content));
  row.error_digest = digest(optionalText(event?.error));
  return row;
}


function validateRow(row) {
  requiredText("event_type", row.event_type);
  requiredText("agent", row.agent);
  requiredText("outcome", row.outcome);
  if (!EVENT_TYPES.has(row.event_type) || !OUTCOMES.has(row.outcome)) {
    throw new Error("invalid telemetry event classification");
  }
}


function ensureOwnerOnlyFile(path) {
  chmodSync(path, 0o600);
}


function ensureDatabasePath(path) {
  mkdirSync(dirname(path), { recursive: true, mode: 0o700 });
  if (!existsSync(path)) {
    const descriptor = openSync(path, "a", 0o600);
    closeSync(descriptor);
  }
  ensureOwnerOnlyFile(path);
}


function hardenSQLiteFiles(path) {
  for (const candidate of [path, `${path}-wal`, `${path}-shm`]) {
    if (existsSync(candidate)) {
      ensureOwnerOnlyFile(candidate);
    }
  }
}


function openDatabase(path) {
  ensureDatabasePath(path);
  const database = new DatabaseSync(path, { timeout: SQLITE_BUSY_TIMEOUT_MS });
  database.exec("PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;");
  const version = Number(database.prepare("PRAGMA user_version").get().user_version);
  if (version > SCHEMA_VERSION) {
    database.close();
    throw new Error("unsupported telemetry schema version");
  }
  database.exec(SCHEMA_SQL);
  if (version < SCHEMA_VERSION) {
    database.exec(`PRAGMA user_version=${SCHEMA_VERSION}`);
  }
  hardenSQLiteFiles(path);
  return database;
}


function writeFallback(path, row, warn) {
  try {
    mkdirSync(dirname(path), { recursive: true, mode: 0o700 });
    appendFileSync(path, `${JSON.stringify(row)}\n`, {
      encoding: "utf8",
      flag: "a",
      mode: 0o600,
    });
    ensureOwnerOnlyFile(path);
    return true;
  } catch {
    warn("[thin-observe] fallback write failed; telemetry dropped");
    return false;
  }
}


export function createTelemetryRecorder(
  config,
  dependencies = {
    env: process.env,
    now: () => new Date(),
    warn: (message) => console.warn(message),
  },
) {
  const agent = requiredText("agent", config?.agent);
  const dbPath = requireAbsolutePath("dbPath", config?.dbPath);
  const fallbackPath = requireAbsolutePath("fallbackPath", config?.fallbackPath);
  const digestKey = dependencies.env?.[DIGEST_KEY_ENV];
  let database = null;

  const digest = (value) => {
    if (value === null || value === undefined) {
      return null;
    }
    if (typeof digestKey !== "string" || digestKey.length < 32) {
      throw new Error("telemetry digest key is missing or too short");
    }
    return createHmac("sha256", digestKey).update(String(value), "utf8").digest("hex");
  };

  return {
    digest,
    record(inputRow) {
      const row = { ...inputRow, agent };
      validateRow(row);
      try {
        if (!database) {
          database = openDatabase(dbPath);
        }
        database.prepare(INSERT_SQL).run(row);
        hardenSQLiteFiles(dbPath);
        return "database";
      } catch {
        if (database) {
          try {
            database.close();
          } catch {
            // The error is intentionally not exposed.
          }
          database = null;
        }
        const stored = writeFallback(fallbackPath, row, dependencies.warn);
        dependencies.warn(
          stored
            ? "[thin-observe] database write failed; sanitized fallback used"
            : "[thin-observe] database write failed; telemetry dropped",
        );
        return stored ? "fallback" : "dropped";
      }
    },
    close() {
      if (database) {
        database.close();
        database = null;
      }
    },
  };
}
