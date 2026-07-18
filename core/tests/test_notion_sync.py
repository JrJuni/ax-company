import json

import pytest

import core.notion_sync.__main__ as cli
import core.notion_sync.sync as sync
from core.notion_sync.sync import Change, PagePlan, SyncError


class FakeNtnClient:
    def __init__(self, pages=None):
        self.pages = dict(pages or {})
        self.created = []
        self.edited = []

    def get(self, page_id):
        return self.pages[page_id]

    def create(self, parent_page_id, content):
        page_id = f"00000000-0000-0000-0000-{len(self.pages) + 1:012d}"
        self.pages[page_id] = content
        self.created.append((parent_page_id, page_id))
        return page_id

    def edit(self, page_id, content):
        self.pages[page_id] = content
        self.edited.append(page_id)


@pytest.fixture
def sync_repo(tmp_path, monkeypatch):
    curriculum = tmp_path / "curriculum"
    curriculum.mkdir()
    mapping = curriculum / "notion-map.json"
    state = tmp_path / "logs" / "notion-sync-state.json"
    mapping.write_text('{"version": 1, "pages": {}}\n', encoding="utf-8")
    monkeypatch.setattr(sync, "REPO_ROOT", tmp_path)
    monkeypatch.setenv("AX_NOTION_MAP", str(mapping))
    monkeypatch.setenv("AX_NOTION_STATE", str(state))
    return tmp_path, mapping, state


@pytest.mark.parametrize(
    ("local", "remote", "baseline", "expected"),
    [
        ("same", "same", {"local_hash": "old", "remote_hash": "old"}, Change.UNCHANGED),
        ("local-new", "remote-old", {"local_hash": "local-old", "remote_hash": "remote-old"}, Change.PUSH),
        ("local-old", "remote-new", {"local_hash": "local-old", "remote_hash": "remote-old"}, Change.PULL),
        ("local-new", "remote-new", {"local_hash": "local-old", "remote_hash": "remote-old"}, Change.CONFLICT),
        ("local", "remote", None, Change.BOOTSTRAP_REQUIRED),
    ],
)
def test_classify_change(local, remote, baseline, expected):
    local_hash = sync.content_hash(local)
    remote_hash = sync.content_hash(remote)
    hashed_baseline = None
    if baseline is not None:
        hashed_baseline = {
            "local_hash": sync.content_hash(baseline["local_hash"]),
            "remote_hash": sync.content_hash(baseline["remote_hash"]),
        }

    assert sync.classify_change(local_hash, remote_hash, hashed_baseline) is expected


def test_build_sync_plan_is_preview_only(sync_repo):
    root, mapping_path, state_path = sync_repo
    local = "# Lesson\n"
    remote = "# Lesson\n"
    lesson = root / "curriculum" / "lesson.md"
    lesson.write_text(local, encoding="utf-8")
    mapping_path.write_text(
        json.dumps({"version": 1, "pages": {"curriculum/lesson.md": "page-1"}}),
        encoding="utf-8",
    )
    state_path.parent.mkdir()
    state_path.write_text(
        json.dumps(
            {
                "version": 1,
                "pages": {
                    "curriculum/lesson.md": {
                        "local_hash": sync.content_hash(local),
                        "remote_hash": sync.content_hash(remote),
                    }
                },
            }
        ),
        encoding="utf-8",
    )
    before_mapping = mapping_path.read_bytes()
    before_state = state_path.read_bytes()

    plans = sync.build_sync_plan(FakeNtnClient({"page-1": remote}))

    assert plans[0].change is Change.UNCHANGED
    assert mapping_path.read_bytes() == before_mapping
    assert state_path.read_bytes() == before_state


def test_apply_sync_pushes_and_pulls(sync_repo):
    root, mapping_path, state_path = sync_repo
    push_path = root / "curriculum" / "push.md"
    pull_path = root / "curriculum" / "pull.md"
    push_path.write_text("local new\n", encoding="utf-8")
    pull_path.write_text("local old\n", encoding="utf-8")
    mapping_path.write_text(
        json.dumps(
            {
                "version": 1,
                "pages": {
                    "curriculum/push.md": "push-page",
                    "curriculum/pull.md": "pull-page",
                },
            }
        ),
        encoding="utf-8",
    )
    state_path.parent.mkdir()
    state_path.write_text(
        json.dumps(
            {
                "version": 1,
                "pages": {
                    "curriculum/push.md": {
                        "local_hash": sync.content_hash("local old"),
                        "remote_hash": sync.content_hash("remote old"),
                    },
                    "curriculum/pull.md": {
                        "local_hash": sync.content_hash("local old"),
                        "remote_hash": sync.content_hash("remote old"),
                    },
                },
            }
        ),
        encoding="utf-8",
    )
    client = FakeNtnClient({"push-page": "remote old\n", "pull-page": "remote new\n"})

    plans = sync.build_sync_plan(client)
    sync.apply_sync(plans, client)

    assert {plan.path: plan.change for plan in plans} == {
        "curriculum/pull.md": Change.PULL,
        "curriculum/push.md": Change.PUSH,
    }
    assert client.pages["push-page"] == "local new\n"
    assert pull_path.read_text(encoding="utf-8") == "remote new\n"
    assert set(json.loads(state_path.read_text(encoding="utf-8"))["pages"]) == {
        "curriculum/pull.md",
        "curriculum/push.md",
    }


def test_apply_sync_blocks_all_writes_on_conflict(sync_repo):
    root, _, state_path = sync_repo
    local = root / "curriculum" / "lesson.md"
    local.write_text("local\n", encoding="utf-8")
    plan = PagePlan(
        "curriculum/lesson.md",
        "page-1",
        Change.CONFLICT,
        "local\n",
        "remote\n",
    )
    client = FakeNtnClient({"page-1": "remote\n"})

    with pytest.raises(SyncError):
        sync.apply_sync([plan], client)

    assert local.read_text(encoding="utf-8") == "local\n"
    assert client.edited == []
    assert not state_path.exists()


def test_mapping_cannot_escape_curriculum(sync_repo):
    _, mapping_path, _ = sync_repo
    mapping_path.write_text(
        json.dumps({"version": 1, "pages": {"../secret.md": "page-1"}}),
        encoding="utf-8",
    )

    with pytest.raises(SyncError, match="outside curriculum"):
        sync.build_sync_plan(FakeNtnClient({"page-1": "secret"}))


def test_bootstrap_persists_page_ids_and_is_repeatable(sync_repo, monkeypatch):
    root, mapping_path, state_path = sync_repo
    (root / "curriculum" / "lesson.md").write_text("# Lesson\n", encoding="utf-8")
    monkeypatch.setenv("NOTION_CURRICULUM_ROOT_PAGE_ID", "root-page")
    client = FakeNtnClient()

    first_plan = sync.build_bootstrap_plan()
    sync.apply_bootstrap(first_plan, client)
    second_plan = sync.build_bootstrap_plan()
    sync.apply_bootstrap(second_plan, client)

    mapping = json.loads(mapping_path.read_text(encoding="utf-8"))
    assert mapping["pages"]["curriculum/lesson.md"]
    assert len(client.created) == 1
    assert len(client.edited) == 1
    assert state_path.exists()


def test_cli_apply_does_not_write_runtime_logbook(tmp_path, monkeypatch):
    runtime_db = tmp_path / "activity.db"
    monkeypatch.setenv("AX_LOGBOOK_DB", str(runtime_db))
    monkeypatch.setattr(cli, "NtnClient", lambda: object())
    monkeypatch.setattr(cli, "build_sync_plan", lambda client: [])
    monkeypatch.setattr(cli, "apply_sync", lambda plans, client: None)

    assert cli.main(["sync", "--apply"]) == 0
    assert not runtime_db.exists()


def test_cli_apply_failure_does_not_write_runtime_logbook(
    tmp_path, monkeypatch, capsys
):
    runtime_db = tmp_path / "activity.db"
    monkeypatch.setenv("AX_LOGBOOK_DB", str(runtime_db))
    monkeypatch.setattr(cli, "NtnClient", lambda: object())

    def fail(_client):
        raise SyncError("notion unavailable")

    monkeypatch.setattr(cli, "build_sync_plan", fail)

    assert cli.main(["sync", "--apply"]) == 1
    assert "notion unavailable" in capsys.readouterr().err
    assert not runtime_db.exists()
