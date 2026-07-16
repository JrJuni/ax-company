#!/usr/bin/env bash
set -euo pipefail

repo_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
homes_root=${HERMES_HOMES_ROOT:-"$HOME/hermes-homes"}

for name in chief-of-staff ax-edu audit; do
  source_dir="$repo_root/agents/$name"
  template="$repo_root/infra/homes/$name/config.yaml.template"
  target="$homes_root/$name"

  if grep -q '<PLACEHOLDER>' "$template"; then
    echo "unresolved <PLACEHOLDER> in $template; fill deployment values first" >&2
    exit 65
  fi

  mkdir -p "$target/agents"
  cp -R "$source_dir/." "$target/agents/"
  cp "$template" "$target/config.yaml"

  if command -v hermes >/dev/null 2>&1; then
    hermes gateway restart --home "$target"
  else
    echo "hermes CLI not found; synced $name but skipped gateway restart" >&2
  fi
done
