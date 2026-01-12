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
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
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
    name TEXT NOT NULL,
    sets INTEGER,
    reps TEXT,
    weight REAL,
    unit TEXT DEFAULT 'lbs' CHECK (unit IN ('lbs', 'kg', 'bodyweight', 'seconds')),
    is_warmup BOOLEAN DEFAULT 0,
    notes TEXT,
    order_index INTEGER,
    FOREIGN KEY (session_id) REFERENCES workout_sessions(id) ON DELETE CASCADE
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_sessions_date ON workout_sessions(date DESC);
CREATE INDEX IF NOT EXISTS idx_sessions_status ON workout_sessions(status);
CREATE INDEX IF NOT EXISTS idx_sessions_plan ON workout_sessions(plan_id);
CREATE INDEX IF NOT EXISTS idx_entries_session ON exercise_entries(session_id);
CREATE INDEX IF NOT EXISTS idx_entries_name ON exercise_entries(name);
CREATE INDEX IF NOT EXISTS idx_plans_active ON plans(is_active);
"""
