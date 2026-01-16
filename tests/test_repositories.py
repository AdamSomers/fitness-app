"""Integration tests for repository classes using in-memory SQLite."""
import pytest
from datetime import date, datetime
from database.repositories import (
    ProfileRepository,
    PlanRepository,
    SessionRepository,
    ExerciseRepository,
)
from models.domain import UserProfile, Plan, WorkoutSession, ExerciseEntry


class TestProfileRepository:
    """Tests for ProfileRepository."""

    def test_get_returns_none_when_empty(self, mock_get_connection):
        repo = ProfileRepository()
        assert repo.get() is None

    def test_upsert_creates_profile(self, mock_get_connection):
        repo = ProfileRepository()
        profile = UserProfile(
            goals="Get strong",
            equipment="Barbell",
            injuries="None",
            preferences="Morning"
        )

        repo.upsert(profile)
        result = repo.get()

        assert result is not None
        assert result.goals == "Get strong"
        assert result.equipment == "Barbell"
        assert result.injuries == "None"
        assert result.preferences == "Morning"

    def test_upsert_updates_existing(self, mock_get_connection):
        repo = ProfileRepository()

        repo.upsert(UserProfile(goals="V1"))
        repo.upsert(UserProfile(goals="V2", equipment="Dumbbells"))

        result = repo.get()
        assert result.goals == "V2"
        assert result.equipment == "Dumbbells"

    def test_handles_empty_fields(self, mock_get_connection):
        repo = ProfileRepository()

        repo.upsert(UserProfile(goals="Test", equipment="", injuries="", preferences=""))

        result = repo.get()
        assert result.goals == "Test"
        assert result.equipment == ""


class TestPlanRepository:
    """Tests for PlanRepository."""

    def test_create_returns_id(self, mock_get_connection):
        repo = PlanRepository()
        plan = Plan(name="Test Plan", description="Test description")

        plan_id = repo.create(plan)

        assert plan_id is not None
        assert plan_id > 0

    def test_get_by_id_retrieves_plan(self, mock_get_connection):
        repo = PlanRepository()
        plan_id = repo.create(Plan(name="5x5", description="Strength program"))

        result = repo.get_by_id(plan_id)

        assert result is not None
        assert result.name == "5x5"
        assert result.description == "Strength program"
        assert result.id == plan_id

    def test_get_by_id_returns_none_for_missing(self, mock_get_connection):
        repo = PlanRepository()

        result = repo.get_by_id(999)

        assert result is None

    def test_list_active_filters_archived(self, mock_get_connection):
        repo = PlanRepository()
        repo.create(Plan(name="Active", is_active=True))
        repo.create(Plan(name="Archived", is_active=False))

        active_plans = repo.list_active()

        assert len(active_plans) == 1
        assert active_plans[0].name == "Active"

    def test_list_all_returns_all_plans(self, mock_get_connection):
        repo = PlanRepository()
        repo.create(Plan(name="Active", is_active=True))
        repo.create(Plan(name="Archived", is_active=False))

        all_plans = repo.list_all()

        assert len(all_plans) == 2

    def test_archive_sets_inactive(self, mock_get_connection):
        repo = PlanRepository()
        plan_id = repo.create(Plan(name="Test"))

        repo.archive(plan_id)

        plan = repo.get_by_id(plan_id)
        assert plan.is_active is False

    def test_update_modifies_plan(self, mock_get_connection):
        repo = PlanRepository()
        plan_id = repo.create(Plan(name="Original", description="Desc"))

        plan = repo.get_by_id(plan_id)
        plan.name = "Updated"
        plan.description = "New description"
        repo.update(plan)

        updated = repo.get_by_id(plan_id)
        assert updated.name == "Updated"
        assert updated.description == "New description"

    def test_get_by_name_finds_plan(self, mock_get_connection):
        repo = PlanRepository()
        repo.create(Plan(name="Strength Training", description="5x5"))
        repo.create(Plan(name="Cardio Plan", description="Running"))

        result = repo.get_by_name("Strength Training")

        assert result is not None
        assert result.name == "Strength Training"
        assert result.description == "5x5"

    def test_get_by_name_returns_none_for_missing(self, mock_get_connection):
        repo = PlanRepository()
        repo.create(Plan(name="Existing Plan"))

        result = repo.get_by_name("Nonexistent Plan")

        assert result is None


class TestSessionRepository:
    """Tests for SessionRepository."""

    def test_create_and_retrieve(self, mock_get_connection):
        repo = SessionRepository()
        session = WorkoutSession(
            date=date(2024, 1, 15),
            title="Test Workout",
            status="planned"
        )

        session_id = repo.create(session)
        result = repo.get_by_id(session_id)

        assert result is not None
        assert result.title == "Test Workout"
        assert result.date == date(2024, 1, 15)
        assert result.status == "planned"

    def test_get_by_id_returns_none_for_missing(self, mock_get_connection):
        repo = SessionRepository()

        result = repo.get_by_id(999)

        assert result is None

    def test_get_by_date(self, mock_get_connection):
        repo = SessionRepository()
        repo.create(WorkoutSession(date=date(2024, 1, 15), title="Target"))
        repo.create(WorkoutSession(date=date(2024, 1, 16), title="Other"))

        result = repo.get_by_date(date(2024, 1, 15))

        assert result is not None
        assert result.title == "Target"

    def test_list_recent_orders_by_date(self, mock_get_connection):
        repo = SessionRepository()
        repo.create(WorkoutSession(date=date(2024, 1, 10), title="Old"))
        repo.create(WorkoutSession(date=date(2024, 1, 15), title="New"))

        sessions = repo.list_recent(limit=10)

        assert len(sessions) == 2
        assert sessions[0].title == "New"
        assert sessions[1].title == "Old"

    def test_list_recent_respects_limit(self, mock_get_connection):
        repo = SessionRepository()
        for i in range(5):
            repo.create(WorkoutSession(date=date(2024, 1, i + 1), title=f"Workout {i}"))

        sessions = repo.list_recent(limit=3)

        assert len(sessions) == 3

    def test_list_by_date_range_filters_correctly(self, mock_get_connection):
        repo = SessionRepository()
        repo.create(WorkoutSession(date=date(2024, 1, 10), title="Before", status="completed"))
        repo.create(WorkoutSession(date=date(2024, 1, 15), title="In Range", status="completed"))
        repo.create(WorkoutSession(date=date(2024, 1, 20), title="After", status="planned"))

        # Filter by date range
        sessions = repo.list_by_date_range(
            start_date=date(2024, 1, 12),
            end_date=date(2024, 1, 18),
        )
        assert len(sessions) == 1
        assert sessions[0].title == "In Range"

        # Filter by status
        sessions = repo.list_by_date_range(status="completed")
        assert len(sessions) == 2

        # Combined filters
        sessions = repo.list_by_date_range(
            start_date=date(2024, 1, 12),
            end_date=date(2024, 1, 25),
            status="planned",
        )
        assert len(sessions) == 1
        assert sessions[0].title == "After"

    def test_list_completed_filters_status(self, mock_get_connection):
        repo = SessionRepository()
        repo.create(WorkoutSession(date=date(2024, 1, 15), status="planned"))
        repo.create(WorkoutSession(date=date(2024, 1, 14), status="completed"))
        repo.create(WorkoutSession(date=date(2024, 1, 13), status="skipped"))

        completed = repo.list_completed()

        assert len(completed) == 1
        assert completed[0].status == "completed"

    def test_update_modifies_session(self, mock_get_connection):
        repo = SessionRepository()
        session_id = repo.create(WorkoutSession(
            date=date(2024, 1, 15),
            status="planned"
        ))

        session = repo.get_by_id(session_id)
        session.status = "completed"
        session.notes = "Good workout"
        session.duration_minutes = 45
        repo.update(session)

        updated = repo.get_by_id(session_id)
        assert updated.status == "completed"
        assert updated.notes == "Good workout"
        assert updated.duration_minutes == 45

    def test_update_status(self, mock_get_connection):
        repo = SessionRepository()
        session_id = repo.create(WorkoutSession(date=date(2024, 1, 15), status="planned"))

        repo.update_status(session_id, "completed", datetime(2024, 1, 15, 10, 30))

        session = repo.get_by_id(session_id)
        assert session.status == "completed"
        assert session.completed_at is not None

    def test_get_latest_planned(self, mock_get_connection):
        repo = SessionRepository()
        repo.create(WorkoutSession(date=date(2024, 1, 10), status="completed"))
        repo.create(WorkoutSession(date=date(2024, 1, 15), status="planned", title="Latest"))
        repo.create(WorkoutSession(date=date(2024, 1, 12), status="planned", title="Earlier"))

        latest = repo.get_latest_planned()

        assert latest is not None
        assert latest.title == "Latest"

    def test_get_history_for_llm_empty(self, mock_get_connection):
        repo = SessionRepository()

        history = repo.get_history_for_llm()

        assert "No previous workouts" in history

    def test_get_by_date_and_title_finds_session(self, mock_get_connection):
        repo = SessionRepository()
        repo.create(WorkoutSession(date=date(2024, 1, 15), title="Upper Body"))
        repo.create(WorkoutSession(date=date(2024, 1, 15), title="Lower Body"))
        repo.create(WorkoutSession(date=date(2024, 1, 16), title="Upper Body"))

        result = repo.get_by_date_and_title(date(2024, 1, 15), "Lower Body")

        assert result is not None
        assert result.title == "Lower Body"
        assert result.date == date(2024, 1, 15)

    def test_get_by_date_and_title_returns_none_for_missing(self, mock_get_connection):
        repo = SessionRepository()
        repo.create(WorkoutSession(date=date(2024, 1, 15), title="Upper Body"))

        result = repo.get_by_date_and_title(date(2024, 1, 15), "Nonexistent")

        assert result is None

    def test_delete_removes_session_and_exercises(self, mock_get_connection):
        session_repo = SessionRepository()
        exercise_repo = ExerciseRepository()

        session_id = session_repo.create(WorkoutSession(date=date(2024, 1, 15), title="Test"))
        exercise_repo.bulk_create(session_id, [ExerciseEntry(text="Squat")], "actual")

        session_repo.delete(session_id)

        assert session_repo.get_by_id(session_id) is None
        assert len(exercise_repo.get_by_session(session_id)) == 0


class TestExerciseRepository:
    """Tests for ExerciseRepository."""

    def test_bulk_create_and_retrieve(self, mock_get_connection):
        session_repo = SessionRepository()
        exercise_repo = ExerciseRepository()

        session_id = session_repo.create(WorkoutSession(date=date(2024, 1, 15)))
        exercises = [
            ExerciseEntry(text="Squat: 3x5 @ 155 lbs"),
            ExerciseEntry(text="Bench: 3x5 @ 135 lbs"),
        ]

        exercise_repo.bulk_create(session_id, exercises, entry_type="planned")
        result = exercise_repo.get_by_session(session_id, entry_type="planned")

        assert len(result) == 2
        assert result[0].text == "Squat: 3x5 @ 155 lbs"
        assert result[0].order_index == 0
        assert result[1].text == "Bench: 3x5 @ 135 lbs"
        assert result[1].order_index == 1

    def test_get_by_session_filters_by_type(self, mock_get_connection):
        session_repo = SessionRepository()
        exercise_repo = ExerciseRepository()

        session_id = session_repo.create(WorkoutSession(date=date(2024, 1, 15)))
        exercise_repo.bulk_create(session_id, [ExerciseEntry(text="Planned")], "planned")
        exercise_repo.bulk_create(session_id, [ExerciseEntry(text="Actual")], "actual")

        planned = exercise_repo.get_by_session(session_id, "planned")
        actual = exercise_repo.get_by_session(session_id, "actual")
        all_exercises = exercise_repo.get_by_session(session_id)

        assert len(planned) == 1
        assert planned[0].text == "Planned"
        assert len(actual) == 1
        assert actual[0].text == "Actual"
        assert len(all_exercises) == 2

    def test_delete_by_session_and_type(self, mock_get_connection):
        session_repo = SessionRepository()
        exercise_repo = ExerciseRepository()

        session_id = session_repo.create(WorkoutSession(date=date(2024, 1, 15)))
        exercise_repo.bulk_create(session_id, [ExerciseEntry(text="E1")], "planned")
        exercise_repo.bulk_create(session_id, [ExerciseEntry(text="E2")], "actual")

        exercise_repo.delete_by_session_and_type(session_id, "planned")

        planned = exercise_repo.get_by_session(session_id, "planned")
        actual = exercise_repo.get_by_session(session_id, "actual")

        assert len(planned) == 0
        assert len(actual) == 1

    def test_cascade_delete_on_session_delete(self, mock_get_connection):
        session_repo = SessionRepository()
        exercise_repo = ExerciseRepository()

        session_id = session_repo.create(WorkoutSession(date=date(2024, 1, 15)))
        exercise_repo.bulk_create(session_id, [ExerciseEntry(text="Test")], "actual")

        # Delete the session directly via connection
        from database.connection import get_connection
        conn = get_connection()
        conn.execute("DELETE FROM workout_sessions WHERE id = ?", (session_id,))
        conn.commit()

        # Exercises should be cascade deleted
        exercises = exercise_repo.get_by_session(session_id)
        assert len(exercises) == 0


class TestPlanSessionIntegration:
    """Tests for Plan-Session integration features."""

    def test_session_linked_to_plan(self, mock_get_connection):
        plan_repo = PlanRepository()
        session_repo = SessionRepository()

        plan_id = plan_repo.create(Plan(name="Test Plan"))
        session_id = session_repo.create(WorkoutSession(
            date=date(2024, 1, 15),
            plan_id=plan_id,
            title="Test"
        ))

        session = session_repo.get_by_id(session_id)
        assert session.plan_id == plan_id
        assert session.plan_name == "Test Plan"

    def test_list_recent_filters_by_plan(self, mock_get_connection):
        plan_repo = PlanRepository()
        session_repo = SessionRepository()

        plan1_id = plan_repo.create(Plan(name="Plan 1"))
        plan2_id = plan_repo.create(Plan(name="Plan 2"))

        session_repo.create(WorkoutSession(date=date(2024, 1, 15), plan_id=plan1_id))
        session_repo.create(WorkoutSession(date=date(2024, 1, 14), plan_id=plan2_id))
        session_repo.create(WorkoutSession(date=date(2024, 1, 13), plan_id=plan1_id))

        plan1_sessions = session_repo.list_recent(plan_id=plan1_id)

        assert len(plan1_sessions) == 2
        for session in plan1_sessions:
            assert session.plan_id == plan1_id

    def test_queue_workout(self, mock_get_connection):
        plan_repo = PlanRepository()
        session_repo = SessionRepository()

        plan_id = plan_repo.create(Plan(name="Test Plan"))
        session_id = session_repo.create(WorkoutSession(
            date=date(2024, 1, 15),
            plan_id=plan_id,
            status="planned"
        ))

        plan_repo.queue_workout(plan_id, session_id)
        queued = plan_repo.get_queued_session(plan_id)

        assert queued is not None
        assert queued.id == session_id

    def test_clear_queue(self, mock_get_connection):
        plan_repo = PlanRepository()
        session_repo = SessionRepository()

        plan_id = plan_repo.create(Plan(name="Test Plan"))
        session_id = session_repo.create(WorkoutSession(date=date(2024, 1, 15), plan_id=plan_id))
        plan_repo.queue_workout(plan_id, session_id)

        plan_repo.clear_queue(plan_id)

        plan = plan_repo.get_by_id(plan_id)
        assert plan.queued_session_id is None
