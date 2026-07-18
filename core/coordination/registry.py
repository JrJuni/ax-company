"""SQLite registry for deterministic coordination case and task state."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any

from .contracts import ActorIdentity


SCHEMA_VERSION = 1
MAX_TASK_RETRIES = 2


class RegistryError(ValueError):
    """Base error for invalid registry operations."""


class DuplicateRecordError(RegistryError):
    """Raised when an ID, correlation target, or deduplication key exists."""


class RecordNotFoundError(RegistryError):
    """Raised when a requested case or task does not exist."""


class InvalidTransitionError(RegistryError):
    """Raised when a state transition is not allowed."""


class DeadlineError(RegistryError):
    """Raised when a deadline or operation timestamp is invalid."""


class RetryLimitError(RegistryError):
    """Raised when a task has exhausted the retry budget."""


class CaseState(str, Enum):
    RECEIVED = "received"
    TRIAGED = "triaged"
    WAITING_AGENT = "waiting_agent"
    EVALUATING = "evaluating"
    WAITING_OWNER = "waiting_owner"
    DELIVERING = "delivering"
    CLOSED = "closed"
    FAILED = "failed"
    TIMED_OUT = "timed_out"
    CANCELLED = "cancelled"


class TaskState(str, Enum):
    CREATED = "created"
    DISPATCHED = "dispatched"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    TIMED_OUT = "timed_out"
    CANCELLED = "cancelled"


_CASE_TRANSITIONS = {
    CaseState.RECEIVED: frozenset({CaseState.TRIAGED, CaseState.CANCELLED}),
    CaseState.TRIAGED: frozenset(
        {
            CaseState.WAITING_AGENT,
            CaseState.WAITING_OWNER,
            CaseState.DELIVERING,
            CaseState.FAILED,
            CaseState.CANCELLED,
        }
    ),
    CaseState.WAITING_AGENT: frozenset(
        {
            CaseState.EVALUATING,
            CaseState.WAITING_OWNER,
            CaseState.FAILED,
            CaseState.TIMED_OUT,
            CaseState.CANCELLED,
        }
    ),
    CaseState.EVALUATING: frozenset(
        {
            CaseState.WAITING_AGENT,
            CaseState.WAITING_OWNER,
            CaseState.DELIVERING,
            CaseState.FAILED,
            CaseState.CANCELLED,
        }
    ),
    CaseState.WAITING_OWNER: frozenset(
        {
            CaseState.EVALUATING,
            CaseState.DELIVERING,
            CaseState.TIMED_OUT,
            CaseState.CANCELLED,
        }
    ),
    CaseState.DELIVERING: frozenset({CaseState.CLOSED, CaseState.FAILED}),
    CaseState.CLOSED: frozenset(),
    CaseState.FAILED: frozenset(),
    CaseState.TIMED_OUT: frozenset(),
    CaseState.CANCELLED: frozenset(),
}

_TASK_TRANSITIONS = {
    TaskState.CREATED: frozenset({TaskState.DISPATCHED, TaskState.CANCELLED}),
    TaskState.DISPATCHED: frozenset(
        {
            TaskState.RUNNING,
            TaskState.SUCCEEDED,
            TaskState.FAILED,
            TaskState.TIMED_OUT,
            TaskState.CANCELLED,
        }
    ),
    TaskState.RUNNING: frozenset(
        {
            TaskState.SUCCEEDED,
            TaskState.FAILED,
            TaskState.TIMED_OUT,
            TaskState.CANCELLED,
        }
    ),
    TaskState.SUCCEEDED: frozenset(),
    TaskState.FAILED: frozenset(),
    TaskState.TIMED_OUT: frozenset(),
    TaskState.CANCELLED: frozenset(),
}

_TERMINAL_CASE_STATES = frozenset(
    {CaseState.CLOSED, CaseState.FAILED, CaseState.TIMED_OUT, CaseState.CANCELLED}
)
_TERMINAL_TASK_STATES = frozenset(
    {TaskState.SUCCEEDED, TaskState.TIMED_OUT, TaskState.CANCELLED}
)


def _required_text(label: str, value: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise RegistryError(f"{label} must be a non-empty string")
    return value


def _as_datetime(value: datetime | str, label: str) -> datetime:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError as error:
            raise DeadlineError(f"{label} must be an ISO-8601 timestamp") from error
    if not isinstance(value, datetime) or value.tzinfo is None:
        raise DeadlineError(f"{label} must be timezone-aware")
    return value.astimezone(timezone.utc)


def _timestamp(value: datetime | str | None, label: str) -> str:
    moment = datetime.now(timezone.utc) if value is None else _as_datetime(value, label)
    return moment.isoformat().replace("+00:00", "Z")


def _optional_deadline(
    deadline: datetime | str | None,
    created_at: str,
) -> str | None:
    if deadline is None:
        return None
    normalized = _timestamp(deadline, "deadline")
    if _as_datetime(normalized, "deadline") < _as_datetime(created_at, "created_at"):
        raise DeadlineError("deadline must not be earlier than created_at")
    return normalized


class CoordinationRegistry:
    """Persist case and task state in one explicitly selected SQLite database."""

    def __init__(self, db_path: str | Path):
        if not isinstance(db_path, (str, Path)) or not str(db_path).strip():
            raise RegistryError("db_path must be an explicit filesystem path")
        if str(db_path) == ":memory:":
            raise RegistryError("db_path must be a persistent filesystem path")
        self.db_path = Path(db_path)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path, timeout=5.0)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 5000")
        return connection

    def _initialize(self) -> None:
        schema_path = Path(__file__).with_name("registry_schema.sql")
        with self._connect() as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
            if version not in {0, SCHEMA_VERSION}:
                raise RegistryError(
                    f"unsupported coordination registry schema version: {version}"
                )
            connection.executescript(schema_path.read_text(encoding="ascii"))

    def create_case(
        self,
        *,
        case_id: str,
        requested_by: ActorIdentity,
        correlation_target: str,
        deduplication_key: str,
        assigned_to: ActorIdentity | None = None,
        deadline: datetime | str | None = None,
        created_at: datetime | str | None = None,
    ) -> dict[str, Any]:
        _required_text("case_id", case_id)
        _required_text("correlation_target", correlation_target)
        _required_text("deduplication_key", deduplication_key)
        if not isinstance(requested_by, ActorIdentity):
            raise RegistryError("requested_by must be an ActorIdentity")
        if assigned_to is not None and not isinstance(assigned_to, ActorIdentity):
            raise RegistryError("assigned_to must be an ActorIdentity or None")
        created = _timestamp(created_at, "created_at")
        due = _optional_deadline(deadline, created)
        assigned_id = assigned_to.actor_id if assigned_to else None
        assigned_role = assigned_to.role.value if assigned_to else None
        try:
            with self._connect() as connection:
                connection.execute(
                    """
                    INSERT INTO coordination_cases (
                        case_id, requested_by_id, requested_by_role, state,
                        assigned_to_id, assigned_to_role, deadline,
                        correlation_target, deduplication_key, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        case_id,
                        requested_by.actor_id,
                        requested_by.role.value,
                        CaseState.RECEIVED.value,
                        assigned_id,
                        assigned_role,
                        due,
                        correlation_target,
                        deduplication_key,
                        created,
                        created,
                    ),
                )
        except sqlite3.IntegrityError as error:
            raise DuplicateRecordError(
                "case ID, correlation target, or deduplication key already exists"
            ) from error
        return self.get_case(case_id)

    def get_case(self, case_id: str) -> dict[str, Any]:
        return self._get_required("coordination_cases", "case_id", case_id, "case")

    def get_case_by_correlation(self, correlation_target: str) -> dict[str, Any]:
        return self._get_required(
            "coordination_cases",
            "correlation_target",
            correlation_target,
            "case",
        )

    def get_case_by_deduplication_key(
        self, deduplication_key: str
    ) -> dict[str, Any]:
        return self._get_required(
            "coordination_cases",
            "deduplication_key",
            deduplication_key,
            "case",
        )

    def assign_case(
        self,
        case_id: str,
        assigned_to: ActorIdentity | None,
        *,
        at: datetime | str | None = None,
    ) -> dict[str, Any]:
        if assigned_to is not None and not isinstance(assigned_to, ActorIdentity):
            raise RegistryError("assigned_to must be an ActorIdentity or None")
        return self._assign(
            table="coordination_cases",
            id_column="case_id",
            record_id=case_id,
            assigned_to=assigned_to,
            terminal_states=_TERMINAL_CASE_STATES,
            state_type=CaseState,
            at=at,
            label="case",
        )

    def transition_case(
        self,
        case_id: str,
        new_state: CaseState,
        *,
        at: datetime | str | None = None,
    ) -> dict[str, Any]:
        if not isinstance(new_state, CaseState):
            raise RegistryError("new_state must be a CaseState")
        return self._transition(
            table="coordination_cases",
            id_column="case_id",
            record_id=case_id,
            new_state=new_state,
            transitions=_CASE_TRANSITIONS,
            at=at,
            label="case",
        )

    def create_task(
        self,
        *,
        task_id: str,
        case_id: str,
        assigned_to: ActorIdentity,
        correlation_target: str,
        deduplication_key: str,
        parent_task_id: str | None = None,
        deadline: datetime | str | None = None,
        created_at: datetime | str | None = None,
    ) -> dict[str, Any]:
        _required_text("task_id", task_id)
        _required_text("case_id", case_id)
        _required_text("correlation_target", correlation_target)
        _required_text("deduplication_key", deduplication_key)
        if parent_task_id is not None:
            _required_text("parent_task_id", parent_task_id)
        if not isinstance(assigned_to, ActorIdentity):
            raise RegistryError("assigned_to must be an ActorIdentity")
        created = _timestamp(created_at, "created_at")
        due = _optional_deadline(deadline, created)
        try:
            with self._connect() as connection:
                case = connection.execute(
                    "SELECT case_id FROM coordination_cases WHERE case_id = ?",
                    (case_id,),
                ).fetchone()
                if case is None:
                    raise RecordNotFoundError("case does not exist")
                if parent_task_id is not None:
                    parent = connection.execute(
                        "SELECT case_id FROM coordination_tasks WHERE task_id = ?",
                        (parent_task_id,),
                    ).fetchone()
                    if parent is None:
                        raise RecordNotFoundError("parent task does not exist")
                    if parent["case_id"] != case_id:
                        raise RegistryError(
                            "parent task must belong to the same case"
                        )
                connection.execute(
                    """
                    INSERT INTO coordination_tasks (
                        task_id, case_id, parent_task_id,
                        assigned_to_id, assigned_to_role, state, retry_count,
                        deadline, correlation_target, deduplication_key,
                        created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?)
                    """,
                    (
                        task_id,
                        case_id,
                        parent_task_id,
                        assigned_to.actor_id,
                        assigned_to.role.value,
                        TaskState.CREATED.value,
                        due,
                        correlation_target,
                        deduplication_key,
                        created,
                        created,
                    ),
                )
        except sqlite3.IntegrityError as error:
            message = str(error).lower()
            if "foreign key" in message:
                raise RecordNotFoundError(
                    "case or parent task does not exist"
                ) from error
            raise DuplicateRecordError(
                "task ID, correlation target, or deduplication key already exists"
            ) from error
        return self.get_task(task_id)

    def get_task(self, task_id: str) -> dict[str, Any]:
        return self._get_required("coordination_tasks", "task_id", task_id, "task")

    def get_task_by_correlation(self, correlation_target: str) -> dict[str, Any]:
        return self._get_required(
            "coordination_tasks",
            "correlation_target",
            correlation_target,
            "task",
        )

    def get_task_by_deduplication_key(
        self, deduplication_key: str
    ) -> dict[str, Any]:
        return self._get_required(
            "coordination_tasks",
            "deduplication_key",
            deduplication_key,
            "task",
        )

    def assign_task(
        self,
        task_id: str,
        assigned_to: ActorIdentity,
        *,
        at: datetime | str | None = None,
    ) -> dict[str, Any]:
        if not isinstance(assigned_to, ActorIdentity):
            raise RegistryError("assigned_to must be an ActorIdentity")
        return self._assign(
            table="coordination_tasks",
            id_column="task_id",
            record_id=task_id,
            assigned_to=assigned_to,
            terminal_states=_TERMINAL_TASK_STATES,
            state_type=TaskState,
            at=at,
            label="task",
        )

    def list_tasks(self, case_id: str) -> list[dict[str, Any]]:
        _required_text("case_id", case_id)
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT * FROM coordination_tasks
                WHERE case_id = ?
                ORDER BY created_at, task_id
                """,
                (case_id,),
            ).fetchall()
        return [dict(item) for item in rows]

    def transition_task(
        self,
        task_id: str,
        new_state: TaskState,
        *,
        at: datetime | str | None = None,
    ) -> dict[str, Any]:
        if not isinstance(new_state, TaskState):
            raise RegistryError("new_state must be a TaskState")
        return self._transition(
            table="coordination_tasks",
            id_column="task_id",
            record_id=task_id,
            new_state=new_state,
            transitions=_TASK_TRANSITIONS,
            at=at,
            label="task",
        )

    def retry_task(
        self,
        task_id: str,
        *,
        at: datetime | str | None = None,
    ) -> dict[str, Any]:
        moment = _timestamp(at, "at")
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            task = self._select_required(
                connection, "coordination_tasks", "task_id", task_id, "task"
            )
            if TaskState(task["state"]) is not TaskState.FAILED:
                raise InvalidTransitionError("only a failed task can be retried")
            if task["retry_count"] >= MAX_TASK_RETRIES:
                raise RetryLimitError("task retry limit has been reached")
            self._validate_operation_time(task, moment)
            connection.execute(
                """
                UPDATE coordination_tasks
                SET state = ?, retry_count = retry_count + 1, updated_at = ?
                WHERE task_id = ?
                """,
                (TaskState.DISPATCHED.value, moment, task_id),
            )
        return self.get_task(task_id)

    def _get_required(
        self,
        table: str,
        column: str,
        value: str,
        label: str,
    ) -> dict[str, Any]:
        _required_text(column, value)
        with self._connect() as connection:
            return dict(self._select_required(connection, table, column, value, label))

    @staticmethod
    def _select_required(
        connection: sqlite3.Connection,
        table: str,
        column: str,
        value: str,
        label: str,
    ) -> sqlite3.Row:
        row = connection.execute(
            f"SELECT * FROM {table} WHERE {column} = ?", (value,)
        ).fetchone()
        if row is None:
            raise RecordNotFoundError(f"{label} does not exist")
        return row

    def _transition(
        self,
        *,
        table: str,
        id_column: str,
        record_id: str,
        new_state: CaseState | TaskState,
        transitions: dict[Any, frozenset[Any]],
        at: datetime | str | None,
        label: str,
    ) -> dict[str, Any]:
        _required_text(id_column, record_id)
        moment = _timestamp(at, "at")
        enum_type = type(new_state)
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            record = self._select_required(
                connection, table, id_column, record_id, label
            )
            current_state = enum_type(record["state"])
            if new_state not in transitions[current_state]:
                raise InvalidTransitionError(
                    f"cannot transition {label} from "
                    f"{current_state.value} to {new_state.value}"
                )
            self._validate_operation_time(record, moment)
            if new_state.value == "timed_out":
                self._validate_timeout(record, moment)
            connection.execute(
                f"UPDATE {table} SET state = ?, updated_at = ? "
                f"WHERE {id_column} = ?",
                (new_state.value, moment, record_id),
            )
        return self._get_required(table, id_column, record_id, label)

    def _assign(
        self,
        *,
        table: str,
        id_column: str,
        record_id: str,
        assigned_to: ActorIdentity | None,
        terminal_states: frozenset[CaseState] | frozenset[TaskState],
        state_type: type[CaseState] | type[TaskState],
        at: datetime | str | None,
        label: str,
    ) -> dict[str, Any]:
        _required_text(id_column, record_id)
        moment = _timestamp(at, "at")
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            record = self._select_required(
                connection, table, id_column, record_id, label
            )
            if state_type(record["state"]) in terminal_states:
                raise InvalidTransitionError(f"a terminal {label} cannot be reassigned")
            self._validate_operation_time(record, moment)
            actor_id = assigned_to.actor_id if assigned_to else None
            actor_role = assigned_to.role.value if assigned_to else None
            connection.execute(
                f"""
                UPDATE {table}
                SET assigned_to_id = ?, assigned_to_role = ?, updated_at = ?
                WHERE {id_column} = ?
                """,
                (actor_id, actor_role, moment, record_id),
            )
        return self._get_required(table, id_column, record_id, label)

    @staticmethod
    def _validate_operation_time(record: sqlite3.Row, moment: str) -> None:
        updated_at = _as_datetime(record["updated_at"], "updated_at")
        if _as_datetime(moment, "at") < updated_at:
            raise DeadlineError("operation timestamp must not move backward")

    @staticmethod
    def _validate_timeout(record: sqlite3.Row, moment: str) -> None:
        deadline = record["deadline"]
        if deadline is None:
            raise DeadlineError("a record without a deadline cannot time out")
        if _as_datetime(moment, "at") < _as_datetime(deadline, "deadline"):
            raise DeadlineError("a record cannot time out before its deadline")
