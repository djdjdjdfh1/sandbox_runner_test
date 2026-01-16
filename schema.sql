-- Core Tables for Causal Graph Data Model

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE problems (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    title VARCHAR(255) NOT NULL,
    expected_output TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE TABLE attempts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id),
    problem_id UUID NOT NULL REFERENCES problems(id),
    previous_attempt_id UUID REFERENCES attempts(id),

    -- Execution Results
    exit_code INTEGER,
    stdout TEXT,
    stderr TEXT,
    execution_time_ms INTEGER,

    -- Heuristic Diagnosis
    failure_category VARCHAR(50),  -- INTERFACE_MISMATCH, LANGUAGE_UNFAMILIARITY, LOGIC_ERROR, etc.
    heuristic_confidence FLOAT,
    heuristic_reasoning TEXT,

    -- Outcome
    is_success BOOLEAN DEFAULT FALSE,

    -- Timestamps
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_user_problem ON attempts(user_id, problem_id);
CREATE INDEX idx_causal_chain ON attempts(previous_attempt_id);

CREATE TABLE events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    attempt_id UUID NOT NULL REFERENCES attempts(id),

    event_type VARCHAR(30) NOT NULL,  -- FILE_EDIT, ERROR_CLICK, STACK_TRACE_NAV

    -- File Edit Data
    filename VARCHAR(255),
    diff_patch TEXT,

    -- Trigger Data (explicit user actions only)
    triggered_by_line INTEGER,
    triggered_by_error_type VARCHAR(100),

    -- Timing
    dwell_time_ms INTEGER,
    timestamp TIMESTAMP DEFAULT NOW()
);

-- View for extracting failure->correction->success vectors
CREATE VIEW user_learning_vectors AS
SELECT
    a1.user_id,
    a1.problem_id,
    a1.id AS failure_attempt_id,
    a1.failure_category,
    a1.stderr AS failure_error,
    a2.id AS correction_attempt_id,
    a3.id AS success_attempt_id,
    a3.created_at - a1.created_at AS resolution_duration
FROM attempts a1
JOIN attempts a2 ON a2.previous_attempt_id = a1.id
JOIN attempts a3 ON a3.previous_attempt_id = a2.id AND a3.is_success = TRUE
WHERE a1.is_success = FALSE;
