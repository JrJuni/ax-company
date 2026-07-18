CREATE TABLE IF NOT EXISTS coordination_cases (
    case_id TEXT PRIMARY KEY,
    requested_by_id TEXT NOT NULL,
    requested_by_role TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN (
        'received', 'triaged', 'waiting_agent', 'evaluating',
        'waiting_owner', 'delivering', 'closed', 'failed',
        'timed_out', 'cancelled'
    )),
    assigned_to_id TEXT,
    assigned_to_role TEXT,
    deadline TEXT,
    correlation_target TEXT NOT NULL UNIQUE,
    deduplication_key TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    CHECK (
        (assigned_to_id IS NULL AND assigned_to_role IS NULL)
        OR (assigned_to_id IS NOT NULL AND assigned_to_role IS NOT NULL)
    )
);

CREATE TABLE IF NOT EXISTS coordination_tasks (
    task_id TEXT PRIMARY KEY,
    case_id TEXT NOT NULL REFERENCES coordination_cases(case_id),
    parent_task_id TEXT REFERENCES coordination_tasks(task_id),
    assigned_to_id TEXT NOT NULL,
    assigned_to_role TEXT NOT NULL,
    state TEXT NOT NULL CHECK (state IN (
        'created', 'dispatched', 'running', 'succeeded',
        'failed', 'timed_out', 'cancelled'
    )),
    retry_count INTEGER NOT NULL DEFAULT 0 CHECK (retry_count BETWEEN 0 AND 2),
    deadline TEXT,
    correlation_target TEXT NOT NULL UNIQUE,
    deduplication_key TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_coordination_cases_state
    ON coordination_cases (state, updated_at);
CREATE INDEX IF NOT EXISTS idx_coordination_tasks_case
    ON coordination_tasks (case_id, created_at);
CREATE INDEX IF NOT EXISTS idx_coordination_tasks_state
    ON coordination_tasks (state, updated_at);

PRAGMA user_version = 1;
