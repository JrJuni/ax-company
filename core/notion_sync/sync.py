"""Plan and apply Markdown synchronization through the official Notion CLI."""

from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Any


REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_MAP_PATH = REPO_ROOT / "curriculum" / "notion-map.json"
DEFAULT_STATE_PATH = REPO_ROOT / "logs" / "notion-sync-state.json"
PAGE_ID_PATTERN = re.compile(
    r"[0-9a-fA-F]{8}-?[0-9a-fA-F]{4}-?[0-9a-fA-F]{4}-?"
    r"[0-9a-fA-F]{4}-?[0-9a-fA-F]{12}"
)


class SyncError(RuntimeError):
    """Raised when local state or the Notion CLI cannot complete an operation."""


class Change(str, Enum):
    UNCHANGED = "unchanged"
    PUSH = "push"
    PULL = "pull"
    CONFLICT = "conflict"
    BOOTSTRAP_REQUIRED = "bootstrap-required"
    MISSING_LOCAL = "missing-local"


@dataclass(frozen=True)
class PagePlan:
    path: str
    page_id: str | None
    change: Change
    local_content: str | None
    remote_content: str | None


def normalize_content(content: str) -> str:
    """Normalize line endings and keep exactly one trailing newline."""

    return content.replace("\r\n", "\n").replace("\r", "\n").rstrip("\n") + "\n"


def content_hash(content: str) -> str:
    return hashlib.sha256(normalize_content(content).encode("utf-8")).hexdigest()


def classify_change(
    local_hash: str,
    remote_hash: str,
    baseline: dict[str, str] | None,
) -> Change:
    """Classify current hashes without choosing a conflict winner."""

    if baseline is None:
        return Change.BOOTSTRAP_REQUIRED
    local_changed = local_hash != baseline.get("local_hash")
    remote_changed = remote_hash != baseline.get("remote_hash")
    if local_hash == remote_hash:
        return Change.UNCHANGED
    if local_changed and remote_changed:
        return Change.CONFLICT
    if local_changed:
        return Change.PUSH
    if remote_changed:
        return Change.PULL
    return Change.UNCHANGED


class NtnClient:
    """Small subprocess adapter for `ntn pages` Markdown commands."""

    def _run(self, arguments: list[str], content: str | None = None) -> str:
        try:
            result = subprocess.run(
                ["ntn", *arguments],
                input=content,
                text=True,
                capture_output=True,
                check=False,
            )
        except FileNotFoundError as exc:
            raise SyncError("ntn CLI is not installed or not on PATH") from exc
        if result.returncode != 0:
            message = result.stderr.strip() or "ntn command failed"
            raise SyncError(message)
        return result.stdout

    def get(self, page_id: str) -> str:
        return normalize_content(self._run(["pages", "get", page_id]))

    def create(self, parent_page_id: str, content: str) -> str:
        output = self._run(
            ["pages", "create", "--parent", f"page:{parent_page_id}"],
            normalize_content(content),
        )
        match = PAGE_ID_PATTERN.search(output)
        if match is None:
            raise SyncError("ntn create output did not contain a Notion page ID")
        return match.group(0)

    def edit(self, page_id: str, content: str) -> None:
        self._run(["pages", "edit", page_id], normalize_content(content))


def _load_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
    if not path.exists():
        return default
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise SyncError(f"cannot read JSON state: {path}") from exc
    if not isinstance(value, dict):
        raise SyncError(f"JSON root must be an object: {path}")
    return value


def _write_json(path: Path, value: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def _paths() -> tuple[Path, Path]:
    mapping = Path(os.environ.get("AX_NOTION_MAP", DEFAULT_MAP_PATH))
    state = Path(os.environ.get("AX_NOTION_STATE", DEFAULT_STATE_PATH))
    return mapping, state


def discover_curriculum() -> list[str]:
    return sorted(
        path.relative_to(REPO_ROOT).as_posix()
        for path in (REPO_ROOT / "curriculum").rglob("*.md")
    )


def curriculum_path(relative_path: str) -> Path:
    """Resolve one mapped Markdown path without allowing curriculum escape."""

    curriculum_root = (REPO_ROOT / "curriculum").resolve()
    candidate = (REPO_ROOT / relative_path).resolve()
    try:
        candidate.relative_to(curriculum_root)
    except ValueError as exc:
        raise SyncError(f"mapped path is outside curriculum: {relative_path}") from exc
    if candidate.suffix.lower() != ".md":
        raise SyncError(f"mapped path is not Markdown: {relative_path}")
    return candidate


def build_sync_plan(client: NtnClient) -> list[PagePlan]:
    mapping_path, state_path = _paths()
    mapping = _load_json(mapping_path, {"version": 1, "pages": {}})
    state = _load_json(state_path, {"version": 1, "pages": {}})
    mapped_pages = mapping.get("pages", {})
    state_pages = state.get("pages", {})
    if not isinstance(mapped_pages, dict) or not isinstance(state_pages, dict):
        raise SyncError("mapping and state pages must be objects")

    plans: list[PagePlan] = []
    discovered = set(discover_curriculum())
    for path in sorted(discovered | set(mapped_pages)):
        page_id = mapped_pages.get(path)
        local_path = curriculum_path(path)
        if not local_path.exists():
            plans.append(PagePlan(path, page_id, Change.MISSING_LOCAL, None, None))
        elif not page_id:
            plans.append(
                PagePlan(path, None, Change.BOOTSTRAP_REQUIRED, local_path.read_text(encoding="utf-8"), None)
            )
        else:
            local = normalize_content(local_path.read_text(encoding="utf-8"))
            remote = client.get(str(page_id))
            change = classify_change(content_hash(local), content_hash(remote), state_pages.get(path))
            plans.append(PagePlan(path, str(page_id), change, local, remote))
    return plans


def build_bootstrap_plan() -> list[PagePlan]:
    mapping_path, _ = _paths()
    mapping = _load_json(mapping_path, {"version": 1, "pages": {}})
    mapped_pages = mapping.get("pages", {})
    if not isinstance(mapped_pages, dict):
        raise SyncError("mapping pages must be an object")
    return [
        PagePlan(
            path,
            mapped_pages.get(path),
            Change.PUSH,
            normalize_content(curriculum_path(path).read_text(encoding="utf-8")),
            None,
        )
        for path in discover_curriculum()
    ]


def _save_baseline(state: dict[str, Any], plan: PagePlan, remote: str) -> None:
    assert plan.local_content is not None
    state.setdefault("pages", {})[plan.path] = {
        "local_hash": content_hash(plan.local_content),
        "remote_hash": content_hash(remote),
    }


def apply_bootstrap(plans: list[PagePlan], client: NtnClient) -> None:
    mapping_path, state_path = _paths()
    mapping = _load_json(mapping_path, {"version": 1, "pages": {}})
    state = _load_json(state_path, {"version": 1, "pages": {}})
    root_page_id = os.environ.get("NOTION_CURRICULUM_ROOT_PAGE_ID")

    for plan in plans:
        assert plan.local_content is not None
        page_id = plan.page_id
        if page_id:
            client.edit(page_id, plan.local_content)
        else:
            if not root_page_id:
                raise SyncError("NOTION_CURRICULUM_ROOT_PAGE_ID is required to create pages")
            page_id = client.create(root_page_id, plan.local_content)
            mapping.setdefault("pages", {})[plan.path] = page_id
            _write_json(mapping_path, mapping)
        remote = client.get(page_id)
        _save_baseline(state, PagePlan(plan.path, page_id, plan.change, plan.local_content, remote), remote)
        _write_json(state_path, state)


def apply_sync(plans: list[PagePlan], client: NtnClient) -> None:
    blocked = {Change.CONFLICT, Change.BOOTSTRAP_REQUIRED, Change.MISSING_LOCAL}
    if any(plan.change in blocked for plan in plans):
        raise SyncError("sync plan contains a conflict or requires bootstrap")

    _, state_path = _paths()
    state = _load_json(state_path, {"version": 1, "pages": {}})
    for plan in plans:
        assert plan.page_id is not None
        if plan.change is Change.PUSH:
            assert plan.local_content is not None
            client.edit(plan.page_id, plan.local_content)
            remote = client.get(plan.page_id)
            _save_baseline(state, plan, remote)
        elif plan.change is Change.PULL:
            assert plan.remote_content is not None
            local_path = curriculum_path(plan.path)
            local_path.write_text(normalize_content(plan.remote_content), encoding="utf-8")
            pulled = PagePlan(plan.path, plan.page_id, plan.change, plan.remote_content, plan.remote_content)
            _save_baseline(state, pulled, plan.remote_content)
        elif plan.change is Change.UNCHANGED:
            assert plan.local_content is not None and plan.remote_content is not None
            _save_baseline(state, plan, plan.remote_content)
        _write_json(state_path, state)
