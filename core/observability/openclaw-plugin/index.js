import { definePluginEntry } from "openclaw/plugin-sdk/plugin-entry";

import { assertSupportedNodeVersion, registerThinObserveHooks } from "./src/plugin.js";

assertSupportedNodeVersion(process.versions.node);

export default definePluginEntry({
  id: "thin-observe",
  name: "Thin Observe",
  description: "Records sanitized OpenClaw message and agent lifecycle telemetry",
  register(api) {
    registerThinObserveHooks(api);
  },
});
