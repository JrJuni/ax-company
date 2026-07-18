"""SQLite-backed runtime task audit logging with an optional JSONL mirror."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


SCHEMA_PATH = Path(__file__).with_name("schema.sql")
DEFAULT_DB_PATH = Path(__file__).resolve().parents[2] / "logs" / "activity.db"
VALID_STATUSES = {"success", "fail", "escalated"}


def _db_path(db_path: str | os.PathLike[str] | None) -> Path:
    return Path(db_path or os.environ.get("AX_LOGBOOK_DB", DEFAULT_DB_PATH))


def _timestamp(value: str | datetime | None = None) -> str:
    if value is None:
        value = datetime.now(timezone.utc)
    if isinstance(value, datetime):
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        value = value.astimezone(timezone.utc).isoformat()
    return str(value)


def _connect(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    with SCHEMA_PATH.open("r", encoding="utf-8") as schema_file:
        connection.executescript(schema_file.read())
    return connection


def log(
    agent: str,
    skill: str,
    task_id: str,
    action: str,
    input_digest: str = "",
    output_digest: str = "",
    status: str = "success",
    error: str | None = None,
    *,
    ts: str | datetime | None = None,
    db_path: str | os.PathLike[str] | None = None,
    jsonl_path: str | os.PathLike[str] | None = None,
) -> dict[str, Any]:
    """Record one agent activity and optionally append the same record to JSONL."""

    if status not in VALID_STATUSES:
        raise ValueError(f"status must be one of {sorted(VALID_STATUSES)}")

    record: dict[str, Any] = {
        "ts": _timestamp(ts),
        "agent": agent,
        "skill": skill,
        "task_id": task_id,
        "action": action,
        "input_digest": input_digest,
        "output_digest": output_digest,
        "status": status,
        "error": error,
    }
    database = _db_path(db_path)
    with _connect(database) as connection:
        connection.execute(
            """
            INSERT INTO activity_logs
                (ts, agent, skill, task_id, action, input_digest,
                 output_digest, status, error)
            VALUES
                (:ts, :agent, :skill, :task_id, :action, :input_digest,
                 :output_digest, :status, :error)
            """,
            record,
        )

    if jsonl_path is not None:
        mirror = Path(jsonl_path)
        mirror.parent.mkdir(parents=True, exist_ok=True)
        with mirror.open("a", encoding="utf-8") as jsonl_file:
            jsonl_file.write(json.dumps(record, ensure_ascii=False) + "\n")

    return record


def query(
    since: str | datetime,
    agent: str | None = None,
    status: str | None = None,
    *,
    db_path: str | os.PathLike[str] | None = None,
) -> list[dict[str, Any]]:
    """Return records at or after ``since``, with optional exact filters."""

    if status is not None and status not in VALID_STATUSES:
        raise ValueError(f"status must be one of {sorted(VALID_STATUSES)}")

    clauses = ["ts >= ?"]
    parameters: list[str] = [_timestamp(since)]
    if agent is not None:
        clauses.append("agent = ?")
        parameters.append(agent)
    if status is not None:
        clauses.append("status = ?")
        parameters.append(status)

    sql = (
        "SELECT ts, agent, skill, task_id, action, input_digest, "
        "output_digest, status, error FROM activity_logs WHERE "
        + " AND ".join(clauses)
        + " ORDER BY ts ASC, id ASC"
    )
    database = _db_path(db_path)
    with _connect(database) as connection:
        return [dict(row) for row in connection.execute(sql, parameters).fetchall()]
