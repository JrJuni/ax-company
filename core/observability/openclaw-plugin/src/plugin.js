import { createTelemetryRecorder, mapAgentEnd, mapMessageReceived, mapMessageSent } from "./telemetry.js";


const recorderCache = new Map();


function parseVersion(version) {
  const match = /^(\d+)\.(\d+)\.(\d+)/.exec(version);
  if (!match) {
    throw new Error("thin-observe requires a supported Node version");
  }
  return match.slice(1).map(Number);
}


export function assertSupportedNodeVersion(version) {
  const [major, minor, patch] = parseVersion(version);
  const supportedNode22 = major === 22 && (minor > 22 || (minor === 22 && patch >= 3));
  const supportedNode24 = major === 24 && minor >= 15;
  if (!supportedNode22 && !supportedNode24) {
    throw new Error("thin-observe requires Node 22.22.3+ or Node 24.15+");
  }
}


function cacheKey(config) {
  return `${config.agent}\u0000${config.dbPath}\u0000${config.fallbackPath}`;
}


function recorderFor(config, dependencies) {
  const key = cacheKey(config);
  if (!recorderCache.has(key)) {
    recorderCache.set(key, createTelemetryRecorder(config, dependencies));
  }
  return recorderCache.get(key);
}


function safeHandle(mapper, event, context, config, dependencies) {
  if (!config || typeof config !== "object") {
    dependencies.warn("[thin-observe] invalid plugin config; telemetry dropped");
    return;
  }
  try {
    const recorder = recorderFor(config, dependencies);
    recorder.record(
      mapper(event, context, recorder.digest, dependencies.warn, dependencies.now),
    );
  } catch {
    dependencies.warn("[thin-observe] hook failed; telemetry dropped");
  }
}


export function registerThinObserveHooks(
  api,
  dependencies = {
    env: process.env,
    now: () => new Date(),
    warn: (message) => console.warn(message),
  },
) {
  const config = api?.pluginConfig;
  api.on("message_received", (event, context) => {
    safeHandle(mapMessageReceived, event, context, config, dependencies);
  });
  api.on("agent_end", (event, context) => {
    safeHandle(mapAgentEnd, event, context, config, dependencies);
  });
  api.on("message_sent", (event, context) => {
    safeHandle(mapMessageSent, event, context, config, dependencies);
  });
}


export function clearRecorderCacheForTests() {
  for (const recorder of recorderCache.values()) {
    recorder.close();
  }
  recorderCache.clear();
}
