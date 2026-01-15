"""Shared fixtures for tests."""
import pytest
import sqlite3
from datetime import date, datetime
from models.domain import UserProfile, Plan, WorkoutSession, ExerciseEntry


@pytest.fixture
def sample_profile():
    """Sample user profile for testing."""
    return UserProfile(
        goals="Build strength, improve mobility",
        equipment="Barbell, dumbbells, pull-up bar",
        injuries="Minor lower back tightness",
        preferences="Morning workouts, 45-60 minutes"
    )


@pytest.fixture
def empty_profile():
    """Empty user profile for testing edge cases."""
    return UserProfile()


@pytest.fixture
def partial_profile():
    """Partial profile with only some fields set."""
    return UserProfile(goals="Get fit", equipment="")


@pytest.fixture
def sample_plan():
    """Sample training plan for testing."""
    return Plan(
        id=1,
        name="5x5 Strength Program",
        description="Linear progression program focusing on compound lifts. Train 3 days per week.",
        is_active=True
    )


@pytest.fixture
def sample_session():
    """Sample workout session for testing."""
    return WorkoutSession(
        id=1,
        date=date(2024, 1, 15),
        plan_id=1,
        title="Lower Body Strength",
        status="completed",
        notes="Felt strong today",
        duration_minutes=45
    )


@pytest.fixture
def planned_session():
    """Sample planned (not yet completed) session."""
    return WorkoutSession(
        id=2,
        date=date(2024, 1, 16),
        plan_id=1,
        title="Upper Body Push",
        status="planned"
    )


@pytest.fixture
def sample_exercises():
    """Sample exercise entries for testing."""
    return [
        ExerciseEntry(text="Squat: 3x5 @ 155 lbs", entry_type="actual", order_index=0),
        ExerciseEntry(text="Deadlift: 1x5 @ 185 lbs", entry_type="actual", order_index=1),
        ExerciseEntry(text="Leg Press: 3x10 @ 200 lbs", entry_type="actual", order_index=2),
    ]


@pytest.fixture
def planned_exercises():
    """Sample planned exercise entries."""
    return [
        ExerciseEntry(text="Squat: 3x5 @ 155 lbs", entry_type="planned", order_index=0),
        ExerciseEntry(text="Bench Press: 3x5 @ 135 lbs", entry_type="planned", order_index=1),
    ]


@pytest.fixture
def in_memory_db():
    """Create a shared in-memory SQLite database with schema.

    Uses URI mode with cache=shared so multiple connections can access
    the same in-memory database (repositories close connections after use).
    """
    from database.schema import SCHEMA_SQL

    # Use shared cache so multiple connections see the same data
    db_uri = "file:test_db?mode=memory&cache=shared"
    conn = sqlite3.connect(db_uri, uri=True)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.executescript(SCHEMA_SQL)
    yield db_uri
    conn.close()


@pytest.fixture
def mock_get_connection(in_memory_db, monkeypatch):
    """Replace get_connection to use shared in-memory database."""
    def _get_connection():
        conn = sqlite3.connect(in_memory_db, uri=True)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    monkeypatch.setattr("database.connection.get_connection", _get_connection)
    monkeypatch.setattr("database.repositories.get_connection", _get_connection)
    return in_memory_db
