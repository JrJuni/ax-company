#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
homes_root=${OPENCLAW_HOMES_ROOT:-"$HOME/openclaw-homes"}
workspaces_root=${OPENCLAW_WORKSPACES_ROOT:-"$HOME/openclaw-workspaces"}
instances=(chief-of-staff ax-edu audit)
restart=true

for argument in "$@"; do
  case "$argument" in
    --include-rookie) instances+=(rookie) ;;
    --no-restart) restart=false ;;
    *) echo "usage: $0 [--include-rookie] [--no-restart]" >&2; exit 64 ;;
  esac
done

command -v openclaw >/dev/null 2>&1 || {
  echo "openclaw CLI is required; install it before deployment" >&2
  exit 69
}

for name in "${instances[@]}"; do
  source_dir="$repo_root/agents/$name"
  template="$repo_root/infra/openclaw/$name/openclaw.json5.template"

  [[ -d "$source_dir" ]] || { echo "missing agent source: $source_dir" >&2; exit 66; }
  [[ -f "$template" ]] || { echo "missing config template: $template" >&2; exit 66; }
  if grep -q '<PLACEHOLDER>' "$template"; then
    echo "unresolved <PLACEHOLDER> in $template" >&2
    exit 65
  fi
done

mkdir -p "$homes_root" "$workspaces_root"
homes_root=$(cd "$homes_root" && pwd -P)
workspaces_root=$(cd "$workspaces_root" && pwd -P)
if [[ "$homes_root" == "/" || "$workspaces_root" == "/" ]]; then
  echo "refusing to deploy into a filesystem root" >&2
  exit 65
fi

for name in "${instances[@]}"; do
  source_dir="$repo_root/agents/$name"
  template="$repo_root/infra/openclaw/$name/openclaw.json5.template"
  state_dir="$homes_root/$name"
  workspace="$workspaces_root/$name"
  config="$state_dir/openclaw.json"

  case "$workspace" in
    "$workspaces_root"/*) ;;
    *) echo "workspace escaped deployment root: $workspace" >&2; exit 65 ;;
  esac

  mkdir -p "$state_dir" "$workspace"
  rm -rf "$workspace/skills" "$workspace/cron"
  rm -f "$workspace/AGENTS.md" "$workspace/SOUL.md"
  cp -R "$source_dir/." "$workspace/"
  cp "$template" "$config"

  OPENCLAW_STATE_DIR="$state_dir" \
  OPENCLAW_CONFIG_PATH="$config" \
  OPENCLAW_WORKSPACE="$workspace" \
    openclaw config validate

  if [[ "$restart" == true ]]; then
    OPENCLAW_STATE_DIR="$state_dir" \
    OPENCLAW_CONFIG_PATH="$config" \
    OPENCLAW_WORKSPACE="$workspace" \
      openclaw gateway restart
  fi
done
