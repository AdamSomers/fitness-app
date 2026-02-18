"""Shared fixtures for tests."""
import pytest
from datetime import date, datetime

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from models.domain import UserProfile, Plan, WorkoutSession, ExerciseEntry
from database.models import Base, User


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
def test_engine():
    """Create an in-memory SQLite engine for testing."""
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(bind=engine)
    return engine


@pytest.fixture
def test_db(test_engine, monkeypatch):
    """Replace database connection with test engine.

    Creates a test user (id=1) and patches get_db to use the test engine.
    """
    TestSession = sessionmaker(bind=test_engine, autoflush=False, expire_on_commit=False)

    def _get_db():
        return TestSession()

    monkeypatch.setattr("database.connection.get_db", _get_db)
    monkeypatch.setattr("database.repositories.get_db", _get_db)

    # Create a test user
    db = TestSession()
    user = User(email="test@example.com", password_hash="fakehash")
    db.add(user)
    db.commit()
    db.close()

    return TestSession
