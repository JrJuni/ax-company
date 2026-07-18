import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from core.coordination import (
    ActorIdentity,
    ActorRole,
    CaseState,
    CoordinationRegistry,
    DeadlineError,
    DuplicateRecordError,
    InvalidTransitionError,
    RecordNotFoundError,
    RegistryError,
    RetryLimitError,
    TaskState,
)


NOW = datetime(2026, 7, 19, 9, 0, tzinfo=timezone.utc)
OWNER = ActorIdentity("owner-1", ActorRole.OWNER)
COS = ActorIdentity("chief-of-staff", ActorRole.CHIEF_OF_STAFF)
AX = ActorIdentity("ax-edu", ActorRole.DOMAIN_AGENT)


@pytest.fixture
def registry(tmp_path):
    return CoordinationRegistry(tmp_path / "coordination.db")


def create_case(registry, **overrides):
    values = {
        "case_id": "case-1",
        "requested_by": OWNER,
        "assigned_to": COS,
        "correlation_target": "slack:C1:thread-1",
        "deduplication_key": "request-digest-1",
        "deadline": NOW + timedelta(hours=1),
        "created_at": NOW,
    }
    values.update(overrides)
    return registry.create_case(**values)


def create_task(registry, **overrides):
    values = {
        "task_id": "task-1",
        "case_id": "case-1",
        "assigned_to": AX,
        "correlation_target": "slack:C2:thread-2",
        "deduplication_key": "dispatch-digest-1",
        "deadline": NOW + timedelta(minutes=30),
        "created_at": NOW,
    }
    values.update(overrides)
    return registry.create_task(**values)


def test_creates_and_finds_case_by_id_and_correlation(registry):
    case = create_case(registry)

    assert case["state"] == CaseState.RECEIVED.value
    assert case["requested_by_role"] == ActorRole.OWNER.value
    assert case["assigned_to_id"] == COS.actor_id
    assert registry.get_case_by_correlation("slack:C1:thread-1") == case


def test_case_supports_owner_waiting_and_terminal_delivery_path(registry):
    create_case(registry)

    registry.transition_case("case-1", CaseState.TRIAGED, at=NOW)
    waiting = registry.transition_case("case-1", CaseState.WAITING_OWNER, at=NOW)
    registry.transition_case("case-1", CaseState.DELIVERING, at=NOW)
    closed = registry.transition_case("case-1", CaseState.CLOSED, at=NOW)

    assert waiting["state"] == "waiting_owner"
    assert closed["state"] == "closed"


def test_case_assignment_and_deduplication_lookup(registry):
    create_case(registry)
    unassigned = registry.assign_case("case-1", None, at=NOW)

    assert (
        registry.get_case_by_deduplication_key("request-digest-1")["case_id"]
        == "case-1"
    )
    assert unassigned["assigned_to_id"] is None
    assert unassigned["assigned_to_role"] is None


def test_rejects_invalid_case_transition_without_changing_record(registry):
    create_case(registry)

    with pytest.raises(InvalidTransitionError):
        registry.transition_case("case-1", CaseState.CLOSED, at=NOW)

    assert registry.get_case("case-1")["state"] == "received"


@pytest.mark.parametrize(
    ("field", "duplicate_value"),
    [
        ("case_id", "case-1"),
        ("correlation_target", "slack:C1:thread-1"),
        ("deduplication_key", "request-digest-1"),
    ],
)
def test_case_duplicates_fail_without_partial_write(registry, field, duplicate_value):
    create_case(registry)
    duplicate = {
        "case_id": "case-2",
        "correlation_target": "slack:C1:thread-new",
        "deduplication_key": "request-digest-new",
    }
    duplicate[field] = duplicate_value

    with pytest.raises(DuplicateRecordError):
        create_case(registry, **duplicate)

    with sqlite3.connect(registry.db_path) as connection:
        row = connection.execute("SELECT COUNT(*) FROM coordination_cases").fetchone()
        count = row[0]
    assert count == 1


def test_creates_task_and_lists_case_tasks_in_stable_order(registry):
    create_case(registry)
    first = create_task(registry)
    second = create_task(
        registry,
        task_id="task-2",
        correlation_target="slack:C2:thread-3",
        deduplication_key="dispatch-digest-2",
        created_at=NOW + timedelta(seconds=1),
    )

    assert first["state"] == TaskState.CREATED.value
    assert registry.get_task_by_correlation("slack:C2:thread-2") == first
    assert [item["task_id"] for item in registry.list_tasks("case-1")] == [
        first["task_id"],
        second["task_id"],
    ]


def test_task_assignment_and_deduplication_lookup(registry):
    create_case(registry)
    create_task(registry)
    reassigned = registry.assign_task("task-1", COS, at=NOW)

    assert (
        registry.get_task_by_deduplication_key("dispatch-digest-1")["task_id"]
        == "task-1"
    )
    assert reassigned["assigned_to_id"] == COS.actor_id
    assert reassigned["assigned_to_role"] == ActorRole.CHIEF_OF_STAFF.value


def test_task_requires_existing_case_and_parent(registry):
    with pytest.raises(RecordNotFoundError):
        create_task(registry)

    create_case(registry)
    with pytest.raises(RecordNotFoundError):
        create_task(registry, parent_task_id="missing-task")


def test_parent_task_must_belong_to_the_same_case(registry):
    create_case(registry)
    create_task(registry)
    create_case(
        registry,
        case_id="case-2",
        correlation_target="slack:C1:thread-other",
        deduplication_key="request-digest-other",
    )

    with pytest.raises(RegistryError, match="same case"):
        create_task(
            registry,
            task_id="task-2",
            case_id="case-2",
            parent_task_id="task-1",
            correlation_target="slack:C2:thread-other",
            deduplication_key="dispatch-digest-other",
        )


def test_failed_task_can_retry_twice_and_no_more(registry):
    create_case(registry)
    create_task(registry)
    registry.transition_task("task-1", TaskState.DISPATCHED, at=NOW)

    for expected_count in (1, 2):
        registry.transition_task("task-1", TaskState.FAILED, at=NOW)
        retried = registry.retry_task("task-1", at=NOW)
        assert retried["state"] == "dispatched"
        assert retried["retry_count"] == expected_count

    registry.transition_task("task-1", TaskState.FAILED, at=NOW)
    with pytest.raises(RetryLimitError):
        registry.retry_task("task-1", at=NOW)
    assert registry.get_task("task-1")["retry_count"] == 2


def test_retry_requires_failed_state(registry):
    create_case(registry)
    create_task(registry)

    with pytest.raises(InvalidTransitionError):
        registry.retry_task("task-1", at=NOW)


def test_timeout_requires_a_reached_deadline(registry):
    create_case(registry)
    create_task(registry)
    registry.transition_task("task-1", TaskState.DISPATCHED, at=NOW)

    with pytest.raises(DeadlineError):
        registry.transition_task(
            "task-1", TaskState.TIMED_OUT, at=NOW + timedelta(minutes=29)
        )
    timed_out = registry.transition_task(
        "task-1", TaskState.TIMED_OUT, at=NOW + timedelta(minutes=30)
    )
    assert timed_out["state"] == "timed_out"


def test_timeout_requires_a_deadline(registry):
    create_case(registry)
    create_task(registry, deadline=None)
    registry.transition_task("task-1", TaskState.DISPATCHED, at=NOW)

    with pytest.raises(DeadlineError):
        registry.transition_task("task-1", TaskState.TIMED_OUT, at=NOW)


def test_rejects_naive_deadline_and_timestamp_that_moves_backward(registry):
    with pytest.raises(DeadlineError):
        create_case(registry, deadline=datetime(2026, 7, 19, 10, 0))

    create_case(registry)
    registry.transition_case(
        "case-1", CaseState.TRIAGED, at=NOW + timedelta(minutes=1)
    )
    with pytest.raises(DeadlineError):
        registry.transition_case("case-1", CaseState.WAITING_OWNER, at=NOW)


def test_task_duplicate_rolls_back_and_does_not_change_case(registry):
    create_case(registry)
    create_task(registry)

    with pytest.raises(DuplicateRecordError):
        create_task(
            registry,
            task_id="task-2",
            correlation_target="slack:C2:thread-2",
            deduplication_key="dispatch-digest-2",
        )

    assert len(registry.list_tasks("case-1")) == 1
    assert registry.get_case("case-1")["state"] == "received"


def test_unknown_records_are_explicit(registry):
    with pytest.raises(RecordNotFoundError):
        registry.get_case("missing-case")
    with pytest.raises(RecordNotFoundError):
        registry.get_task("missing-task")


def test_registry_database_is_explicit_and_versioned(tmp_path):
    db_path = tmp_path / "coordination.db"
    CoordinationRegistry(db_path)

    with sqlite3.connect(db_path) as connection:
        assert connection.execute("PRAGMA user_version").fetchone()[0] == 1

    unrelated = tmp_path / "runtime-logbook.db"
    assert not unrelated.exists()


def test_two_registry_instances_write_to_the_same_database(tmp_path):
    db_path = tmp_path / "coordination.db"
    first = CoordinationRegistry(db_path)
    second = CoordinationRegistry(db_path)
    create_case(first)
    create_task(second)

    assert first.get_task("task-1")["case_id"] == "case-1"
    assert second.get_case("case-1")["state"] == "received"


def test_rejects_in_memory_and_newer_schema_version(tmp_path):
    with pytest.raises(RegistryError):
        CoordinationRegistry(":memory:")

    db_path = tmp_path / "newer.db"
    with sqlite3.connect(db_path) as connection:
        connection.execute("PRAGMA user_version = 2")
    with pytest.raises(RegistryError, match="unsupported"):
        CoordinationRegistry(db_path)
