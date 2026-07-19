import assert from "node:assert/strict";
import { existsSync, mkdtempSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { afterEach, test } from "node:test";
import { DatabaseSync } from "node:sqlite";

import {
  assertSupportedNodeVersion,
  clearRecorderCacheForTests,
  registerThinObserveHooks,
} from "../src/plugin.js";
import {
  DIGEST_KEY_ENV,
  SQLITE_BUSY_TIMEOUT_MS,
  createTelemetryRecorder,
  extractLastAssistantText,
  mapAgentEnd,
  mapMessageReceived,
  mapMessageSent,
} from "../src/telemetry.js";


const DIGEST_KEY = "test-only-digest-key-with-at-least-32-bytes";


afterEach(() => {
  clearRecorderCacheForTests();
});


function fixturePaths() {
  const root = mkdtempSync(join(tmpdir(), "thin-observe-"));
  return {
    root,
    dbPath: join(root, "telemetry.db"),
    fallbackPath: join(root, "fallback.jsonl"),
  };
}


function recorder(paths, overrides = {}) {
  return createTelemetryRecorder(
    {
      agent: "ax-edu",
      dbPath: paths.dbPath,
      fallbackPath: paths.fallbackPath,
    },
    {
      env: { [DIGEST_KEY_ENV]: DIGEST_KEY },
      now: () => new Date("2026-07-19T00:00:00.000Z"),
      warn: () => {},
      ...overrides,
    },
  );
}


function rows(dbPath) {
  const database = new DatabaseSync(dbPath, { readOnly: true });
  try {
    return database.prepare("SELECT * FROM telemetry_events ORDER BY id").all();
  } finally {
    database.close();
  }
}


function assertOwnerOnlyOnPosix(path) {
  if (process.platform !== "win32") {
    assert.equal(statSync(path).mode & 0o777, 0o600);
  }
}


test("supported Node versions are explicit", () => {
  assert.doesNotThrow(() => assertSupportedNodeVersion("22.22.3"));
  assert.doesNotThrow(() => assertSupportedNodeVersion("24.15.0"));
  assert.throws(() => assertSupportedNodeVersion("24.12.0"));
  assert.throws(() => assertSupportedNodeVersion("23.11.0"));
});


test("writer records the three event types with exact run correlation", () => {
  const paths = fixturePaths();
  const writer = recorder(paths);
  const context = {
    runId: "run-1",
    sessionKey: "slack:private:secret-session",
    traceId: "trace-1",
  };

  writer.record(
    mapMessageReceived(
      {
        content: "secret inbound text",
        messageId: "message-1",
        metadata: { axCoordination: { caseId: "case-1", taskId: "task-1" } },
      },
      context,
      writer.digest,
      () => {},
      () => new Date("2026-07-19T00:00:00.000Z"),
    ),
  );
  writer.record(
    mapAgentEnd(
      {
        runId: "run-1",
        success: true,
        durationMs: 125,
        messages: [{ role: "assistant", content: "secret assistant text" }],
      },
      context,
      writer.digest,
      () => {},
      () => new Date("2026-07-19T00:00:01.000Z"),
    ),
  );
  writer.record(
    mapMessageSent(
      {
        content: "secret outbound text",
        success: true,
        messageId: "message-2",
        sessionKey: context.sessionKey,
      },
      {},
      writer.digest,
      () => {},
      () => new Date("2026-07-19T00:00:02.000Z"),
    ),
  );
  writer.close();

  const stored = rows(paths.dbPath);
  assert.deepEqual(
    stored.map((row) => [row.event_type, row.outcome]),
    [
      ["message_received", "observed"],
      ["agent_end", "success"],
      ["message_sent", "success"],
    ],
  );
  assert.equal(stored[0].run_id, stored[1].run_id);
  assert.equal(stored[0].session_digest, stored[1].session_digest);
  assert.equal(stored[1].session_digest, stored[2].session_digest);
  assert.equal(stored[0].case_id, "case-1");
  assert.equal(stored[0].task_id, "task-1");
  assert.equal(stored[1].duration_ms, 125);
});


test("outbound uses session digest without inventing a run id", () => {
  const paths = fixturePaths();
  const writer = recorder(paths);
  const row = mapMessageSent(
    { content: "answer", success: true, sessionKey: "session-1" },
    {},
    writer.digest,
    () => {},
  );

  assert.equal(row.run_id, null);
  assert.equal(row.session_digest, writer.digest("session-1"));
  writer.close();
});


test("message digest links outbound and inbound while failure details stay hashed", () => {
  const paths = fixturePaths();
  const writer = recorder(paths);
  const received = mapMessageReceived(
    { content: "command", messageId: "slack-message-1" },
    { runId: "ax-run-1" },
    writer.digest,
    () => {},
  );
  const sent = mapMessageSent(
    {
      content: "command",
      messageId: "slack-message-1",
      success: false,
      error: "private delivery failure",
    },
    {},
    writer.digest,
    () => {},
  );

  assert.equal(sent.message_digest, received.message_digest);
  assert.equal(sent.outcome, "fail");
  assert.equal(sent.error_digest, writer.digest("private delivery failure"));
  writer.close();
});


test("assistant extraction accepts strings and text blocks only", () => {
  assert.equal(
    extractLastAssistantText([{ role: "assistant", content: "answer" }]),
    "answer",
  );
  assert.equal(
    extractLastAssistantText([
      {
        role: "assistant",
        content: [
          { type: "text", text: "one" },
          { type: "image", data: "secret-image" },
          { type: "text", text: "two" },
        ],
      },
    ]),
    "one\ntwo",
  );
});


test("unknown assistant message shape is omitted with a fixed warning", () => {
  const warnings = [];
  const value = extractLastAssistantText(
    [{ role: "assistant", content: { private: "must-not-log" } }],
    (message) => warnings.push(message),
  );

  assert.equal(value, null);
  assert.deepEqual(warnings, [
    "[thin-observe] unknown assistant message shape; content digest omitted",
  ]);
});


test("raw content, session key, and error never appear in SQLite files", () => {
  const paths = fixturePaths();
  const writer = recorder(paths);
  writer.record(
    mapAgentEnd(
      {
        runId: "run-private",
        success: false,
        error: "private error text",
        messages: [{ role: "assistant", content: "private assistant text" }],
      },
      { sessionKey: "private session key" },
      writer.digest,
      () => {},
    ),
  );
  writer.close();

  for (const suffix of ["", "-wal", "-shm"]) {
    try {
      const content = readFileSync(`${paths.dbPath}${suffix}`).toString("utf8");
      assert.equal(content.includes("private error text"), false);
      assert.equal(content.includes("private assistant text"), false);
      assert.equal(content.includes("private session key"), false);
    } catch (error) {
      if (error.code !== "ENOENT") {
        throw error;
      }
    }
  }
  assertOwnerOnlyOnPosix(paths.dbPath);
});


test("two writers share WAL storage and preserve insertion order", () => {
  const paths = fixturePaths();
  const first = recorder(paths);
  const second = recorder(paths);
  const event = { content: "content", messageId: "message" };

  first.record(mapMessageReceived(event, { runId: "run-1" }, first.digest, () => {}));
  second.record(mapMessageReceived(event, { runId: "run-2" }, second.digest, () => {}));
  first.close();
  second.close();

  assert.deepEqual(rows(paths.dbPath).map((row) => row.run_id), ["run-1", "run-2"]);
  assert.equal(SQLITE_BUSY_TIMEOUT_MS, 250);
});


test("database failure creates a sanitized owner-only fallback", () => {
  const paths = fixturePaths();
  mkdirSync(paths.dbPath);
  const warnings = [];
  const writer = recorder(paths, { warn: (message) => warnings.push(message) });
  const rawContent = "fallback secret content";
  const rawSession = "fallback secret session";
  const row = mapMessageSent(
    { content: rawContent, success: false, error: "fallback secret error" },
    { sessionKey: rawSession },
    writer.digest,
    () => {},
  );

  assert.equal(writer.record(row), "fallback");
  const fallback = readFileSync(paths.fallbackPath, "utf8");
  assert.equal(fallback.includes(rawContent), false);
  assert.equal(fallback.includes(rawSession), false);
  assert.equal(fallback.includes("fallback secret error"), false);
  assertOwnerOnlyOnPosix(paths.fallbackPath);
  assert.deepEqual(warnings, [
    "[thin-observe] database write failed; sanitized fallback used",
  ]);
});


test("newer schema versions fail open into fallback", () => {
  const paths = fixturePaths();
  const future = new DatabaseSync(paths.dbPath);
  future.exec("PRAGMA user_version=2");
  future.close();
  const writer = recorder(paths);

  assert.equal(
    writer.record(
      mapMessageReceived(
        { content: "content" },
        { runId: "run-1" },
        writer.digest,
        () => {},
      ),
    ),
    "fallback",
  );
  assert.match(readFileSync(paths.fallbackPath, "utf8"), /"event_type":"message_received"/);
});


test("hook registration captures API config without relying on hook context", () => {
  const paths = fixturePaths();
  const handlers = new Map();
  const warnings = [];
  registerThinObserveHooks(
    {
      on: (name, handler) => handlers.set(name, handler),
      pluginConfig: {
        agent: "ax-edu",
        dbPath: paths.dbPath,
        fallbackPath: paths.fallbackPath,
      },
    },
    {
      env: { [DIGEST_KEY_ENV]: DIGEST_KEY },
      now: () => new Date("2026-07-19T00:00:00.000Z"),
      warn: (message) => warnings.push(message),
    },
  );

  assert.equal(handlers.size, 3);
  assert.equal(handlers.has("message_received"), true);
  assert.equal(handlers.has("agent_end"), true);
  assert.equal(handlers.has("message_sent"), true);
  assert.equal(statSync(paths.root).isDirectory(), true);
  assert.equal(existsSync(paths.dbPath), false);
  assert.doesNotThrow(() =>
    handlers.get("message_received")({ content: "secret" }, {}),
  );
  assert.equal(existsSync(paths.dbPath), true);
  assert.equal(rows(paths.dbPath).length, 1);
  assert.deepEqual(warnings, []);
});


test("hook handler failures do not propagate", () => {
  const paths = fixturePaths();
  const handlers = new Map();
  const warnings = [];
  registerThinObserveHooks(
    {
      on: (name, handler) => handlers.set(name, handler),
      pluginConfig: {
        agent: "ax-edu",
        dbPath: paths.dbPath,
        fallbackPath: paths.fallbackPath,
      },
    },
    {
      env: {},
      now: () => new Date("2026-07-19T00:00:00.000Z"),
      warn: (message) => warnings.push(message),
    },
  );

  assert.doesNotThrow(() =>
    handlers.get("message_received")({ content: "secret" }, {}),
  );
  assert.equal(existsSync(paths.dbPath), false);
  assert.deepEqual(warnings, ["[thin-observe] hook failed; telemetry dropped"]);
});
