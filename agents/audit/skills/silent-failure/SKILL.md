---
name: silent-failure
description: Detect missing, incomplete, or falsely successful scheduled work.
---

# Silent Failure Audit

Match every wrapper start with a completion, detect missing or long-running schedules, compare artifacts with result records, and flag repeated empty or no-change success. Report the task ID, time range, expected record, and actual record together.

The current scope is limited to available Logbook, wrapper, and approved-artifact evidence. Registry and thin telemetry must be reported as unavailable until an approved runtime activation provides them.
