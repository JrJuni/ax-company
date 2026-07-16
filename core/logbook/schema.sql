CREATE TABLE IF NOT EXISTS activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT NOT NULL,
    agent TEXT NOT NULL,
    skill TEXT NOT NULL,
    task_id TEXT NOT NULL,
    action TEXT NOT NULL,
    input_digest TEXT NOT NULL,
    output_digest TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('success', 'fail', 'escalated')),
    error TEXT
);

CREATE INDEX IF NOT EXISTS idx_activity_logs_ts
    ON activity_logs (ts);
CREATE INDEX IF NOT EXISTS idx_activity_logs_agent_status
    ON activity_logs (agent, status);
CREATE INDEX IF NOT EXISTS idx_activity_logs_task_id
    ON activity_logs (task_id);
