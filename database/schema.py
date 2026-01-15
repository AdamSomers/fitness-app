SCHEMA_SQL = """
-- Single-row user profile
CREATE TABLE IF NOT EXISTS user_profile (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    goals TEXT,
    equipment TEXT,
    injuries TEXT,
    preferences TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Training plans
CREATE TABLE IF NOT EXISTS plans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT 1,
    queued_session_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (queued_session_id) REFERENCES workout_sessions(id) ON DELETE SET NULL
);

-- Workout sessions
CREATE TABLE IF NOT EXISTS workout_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    plan_id INTEGER,
    title TEXT,
    date DATE NOT NULL,
    status TEXT DEFAULT 'planned' CHECK (status IN ('planned', 'completed', 'skipped')),
    notes TEXT,
    duration_minutes INTEGER,
    user_context TEXT,
    llm_reasoning TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    FOREIGN KEY (plan_id) REFERENCES plans(id) ON DELETE SET NULL
);

-- Exercise entries (both planned and actual)
CREATE TABLE IF NOT EXISTS exercise_entries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id INTEGER NOT NULL,
    entry_type TEXT DEFAULT 'actual' CHECK (entry_type IN ('planned', 'actual')),
    text TEXT NOT NULL,
    order_index INTEGER,
    FOREIGN KEY (session_id) REFERENCES workout_sessions(id) ON DELETE CASCADE
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_sessions_date ON workout_sessions(date DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_status ON workout_sessions(status);
CREATE INDEX IF NOT EXISTS idx_sessions_plan ON workout_sessions(plan_id);
CREATE INDEX IF NOT EXISTS idx_entries_session ON exercise_entries(session_id);
CREATE INDEX IF NOT EXISTS idx_plans_active ON plans(is_active);
"""
