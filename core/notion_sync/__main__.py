"""Context-neutral CLI for preview-first curriculum synchronization."""

from __future__ import annotations

import argparse
import sys

from .sync import (
    Change,
    NtnClient,
    SyncError,
    apply_bootstrap,
    apply_sync,
    build_bootstrap_plan,
    build_sync_plan,
)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m core.notion_sync")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("status", help="preview bidirectional changes")
    bootstrap = commands.add_parser("bootstrap", help="initialize Notion from Git curriculum")
    bootstrap.add_argument("--from", dest="source", choices=["git"], required=True)
    bootstrap.add_argument("--apply", action="store_true")
    sync = commands.add_parser("sync", help="preview or apply bidirectional changes")
    sync.add_argument("--apply", action="store_true")
    return parser


def _print_plan(plans: list[object]) -> None:
    for plan in plans:
        print(f"{plan.change.value:18} {plan.path}")


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    client = NtnClient()
    applying = bool(getattr(args, "apply", False))
    try:
        if args.command == "bootstrap":
            plans = build_bootstrap_plan()
            _print_plan(plans)
            if applying:
                apply_bootstrap(plans, client)
        else:
            plans = build_sync_plan(client)
            _print_plan(plans)
            if applying:
                apply_sync(plans, client)

        conflicts = sum(plan.change is Change.CONFLICT for plan in plans)
        blocked = sum(
            plan.change in {Change.BOOTSTRAP_REQUIRED, Change.MISSING_LOCAL} for plan in plans
        )
        if conflicts:
            return 2
        if blocked:
            return 3
        return 0
    except SyncError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
