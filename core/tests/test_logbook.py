import json
from datetime import datetime, timezone

import pytest

from core.logbook.logbook import log, query


def test_log_and_query_round_trip(tmp_path):
    database = tmp_path / "activity.db"
    record = log(
        "ax-edu",
        "qna",
        "task-001",
        "answer learner",
        "question-sha256",
        "answer-sha256",
        db_path=database,
        ts="2026-07-16T01:00:00+00:00",
    )

    rows = query("2026-07-16T00:00:00+00:00", db_path=database)

    assert rows == [record]


def test_query_filters_by_agent_and_status(tmp_path):
    database = tmp_path / "activity.db"
    log("audit", "a2a-log", "a", "inspect", status="success", db_path=database)
    log("audit", "silent-failure", "b", "inspect", status="fail", error="gap", db_path=database)
    log("ax-edu", "qna", "c", "answer", status="fail", error="unknown", db_path=database)

    rows = query(
        datetime(2000, 1, 1, tzinfo=timezone.utc),
        agent="audit",
        status="fail",
        db_path=database,
    )

    assert len(rows) == 1
    assert rows[0]["task_id"] == "b"
    assert rows[0]["error"] == "gap"


def test_jsonl_mirror_matches_database_record(tmp_path):
    database = tmp_path / "activity.db"
    mirror = tmp_path / "backup" / "activity.jsonl"
    record = log(
        "chief-of-staff",
        "report-8h",
        "report-1",
        "summarize",
        status="escalated",
        error="human approval required",
        db_path=database,
        jsonl_path=mirror,
    )

    mirrored = json.loads(mirror.read_text(encoding="utf-8").strip())

    assert mirrored == record
    assert query("2000-01-01T00:00:00+00:00", db_path=database) == [record]


def test_invalid_status_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        log("audit", "a2a-log", "bad", "inspect", status="unknown", db_path=tmp_path / "x.db")
