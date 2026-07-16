#!/usr/bin/env bash
set -uo pipefail

if [[ $# -lt 5 ]]; then
  echo "usage: $0 AGENT SKILL TASK_ID ACTION COMMAND [ARG ...]" >&2
  exit 64
fi

agent=$1
skill=$2
task_id=$3
action=$4
shift 4

db_path=${AX_LOGBOOK_DB:-logs/activity.db}
jsonl_path=${AX_LOGBOOK_JSONL:-logs/activity.jsonl}
started_at=$(date -u +%Y-%m-%dT%H:%M:%SZ)

write_log() {
  local status=$1
  local output_digest=$2
  local error=${3:-}
  AX_CRON_AGENT="$agent" AX_CRON_SKILL="$skill" AX_CRON_TASK_ID="$task_id" \
    AX_CRON_ACTION="$action" AX_CRON_STATUS="$status" AX_CRON_STARTED_AT="$started_at" \
    AX_CRON_OUTPUT_DIGEST="$output_digest" AX_CRON_ERROR="$error" \
    AX_CRON_DB="$db_path" AX_CRON_JSONL="$jsonl_path" \
    python - <<'PY'
import os
from core.logbook.logbook import log

log(
    agent=os.environ["AX_CRON_AGENT"],
    skill=os.environ["AX_CRON_SKILL"],
    task_id=os.environ["AX_CRON_TASK_ID"],
    action=os.environ["AX_CRON_ACTION"],
    input_digest="scheduled_started:" + os.environ["AX_CRON_STARTED_AT"],
    output_digest=os.environ["AX_CRON_OUTPUT_DIGEST"],
    status=os.environ["AX_CRON_STATUS"],
    error=os.environ["AX_CRON_ERROR"] or None,
    db_path=os.environ["AX_CRON_DB"],
    jsonl_path=os.environ["AX_CRON_JSONL"],
)
PY
}

write_log success "scheduled_started" || {
  echo "failed to record scheduled-task start" >&2
  exit 70
}

"$@"
exit_code=$?

if [[ $exit_code -eq 0 ]]; then
  write_log success "scheduled_finished:exit=0" || exit 70
else
  write_log fail "scheduled_finished:exit=$exit_code" "wrapped command failed" || exit 70
fi

exit "$exit_code"
