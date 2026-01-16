"""Tests for service classes with mocked dependencies."""
import pytest
from datetime import date, datetime
from unittest.mock import Mock, patch, MagicMock
from services.workout_generator import WorkoutGenerator
from services.workout_logger import WorkoutLogger
from services.history import HistoryService
from models.domain import UserProfile, Plan, WorkoutSession, ExerciseEntry
from tests.fixtures.sample_llm_responses import (
    WORKOUT_GENERATION_RESPONSE,
    WORKOUT_LOG_RESPONSE,
    WORKOUT_IMPORT_SINGLE,
    WORKOUT_IMPORT_MULTIPLE,
)


class TestWorkoutGenerator:
    """Tests for WorkoutGenerator service."""

    @patch("services.workout_generator.generate_completion")
    @patch("services.workout_generator.ProfileRepository")
    @patch("services.workout_generator.SessionRepository")
    @patch("services.workout_generator.ExerciseRepository")
    @patch("services.workout_generator.PlanRepository")
    def test_generate_creates_session_with_exercises(
        self,
        mock_plan_repo_class,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_profile_repo_class,
        mock_generate_completion,
        sample_profile,
        sample_plan,
    ):
        # Setup mocks
        mock_profile_repo = Mock()
        mock_profile_repo.get.return_value = sample_profile
        mock_profile_repo_class.return_value = mock_profile_repo

        mock_plan_repo = Mock()
        mock_plan_repo.get_by_id.return_value = sample_plan
        mock_plan_repo_class.return_value = mock_plan_repo

        mock_session_repo = Mock()
        mock_session_repo.get_history_for_llm.return_value = "No previous workouts"
        mock_session_repo_class.return_value = mock_session_repo

        mock_exercise_repo_class.return_value = Mock()

        mock_generate_completion.return_value = WORKOUT_GENERATION_RESPONSE

        # Execute
        generator = WorkoutGenerator()
        session = generator.generate(plan_id=1, user_context="Test context")

        # Verify
        assert session.title == "Lower Body Strength Day"
        assert len(session.planned_exercises) == 5
        assert session.status == "planned"
        assert "upper body" in session.llm_reasoning.lower()
        assert session.plan_id == 1
        mock_generate_completion.assert_called_once()

    @patch("services.workout_generator.generate_completion")
    @patch("services.workout_generator.ProfileRepository")
    @patch("services.workout_generator.SessionRepository")
    @patch("services.workout_generator.ExerciseRepository")
    @patch("services.workout_generator.PlanRepository")
    def test_generate_handles_no_profile(
        self,
        mock_plan_repo_class,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_profile_repo_class,
        mock_generate_completion,
    ):
        # Setup mocks - no profile
        mock_profile_repo = Mock()
        mock_profile_repo.get.return_value = None
        mock_profile_repo_class.return_value = mock_profile_repo

        mock_session_repo = Mock()
        mock_session_repo.get_history_for_llm.return_value = ""
        mock_session_repo_class.return_value = mock_session_repo

        mock_plan_repo_class.return_value = Mock()
        mock_exercise_repo_class.return_value = Mock()

        mock_generate_completion.return_value = WORKOUT_GENERATION_RESPONSE

        # Execute
        generator = WorkoutGenerator()
        session = generator.generate()

        # Verify - should still work with empty profile
        assert session is not None
        assert session.title == "Lower Body Strength Day"

    @patch("services.workout_generator.ProfileRepository")
    @patch("services.workout_generator.SessionRepository")
    @patch("services.workout_generator.ExerciseRepository")
    @patch("services.workout_generator.PlanRepository")
    def test_save_session_creates_session_and_exercises(
        self,
        mock_plan_repo_class,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_profile_repo_class,
    ):
        mock_session_repo = Mock()
        mock_session_repo.create.return_value = 42
        mock_session_repo_class.return_value = mock_session_repo

        mock_exercise_repo = Mock()
        mock_exercise_repo_class.return_value = mock_exercise_repo

        mock_profile_repo_class.return_value = Mock()
        mock_plan_repo_class.return_value = Mock()

        exercises = [
            ExerciseEntry(text="Squat: 3x5", entry_type="planned"),
            ExerciseEntry(text="Bench: 3x5", entry_type="planned"),
        ]
        session = WorkoutSession(
            date=date(2024, 1, 15),
            title="Test",
            planned_exercises=exercises
        )

        generator = WorkoutGenerator()
        session_id = generator.save_session(session)

        assert session_id == 42
        mock_session_repo.create.assert_called_once()
        mock_exercise_repo.bulk_create.assert_called_once_with(
            42, exercises, entry_type="planned"
        )


class TestWorkoutLogger:
    """Tests for WorkoutLogger service."""

    @patch("services.workout_logger.generate_completion")
    @patch("services.workout_logger.SessionRepository")
    @patch("services.workout_logger.ExerciseRepository")
    @patch("services.workout_logger.ProfileRepository")
    def test_parse_freeform_returns_exercises_and_notes(
        self,
        mock_profile_repo_class,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_generate_completion,
    ):
        mock_session_repo_class.return_value = Mock()
        mock_exercise_repo_class.return_value = Mock()
        mock_profile_repo_class.return_value = Mock()

        mock_generate_completion.return_value = WORKOUT_LOG_RESPONSE

        logger = WorkoutLogger()
        exercises, notes = logger.parse_freeform("DL 3x5 @ 155")

        assert len(exercises) == 3
        assert exercises[0].text == "Deadlift: 3x5 @ 155 lbs"
        assert exercises[0].entry_type == "actual"
        assert "Grip was fatiguing" in notes

    @patch("services.workout_logger.generate_completion")
    @patch("services.workout_logger.SessionRepository")
    @patch("services.workout_logger.ExerciseRepository")
    @patch("services.workout_logger.ProfileRepository")
    def test_parse_freeform_with_planned_exercises(
        self,
        mock_profile_repo_class,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_generate_completion,
    ):
        mock_session_repo_class.return_value = Mock()
        mock_exercise_repo_class.return_value = Mock()
        mock_profile_repo_class.return_value = Mock()

        mock_generate_completion.return_value = WORKOUT_LOG_RESPONSE

        planned = [ExerciseEntry(text="Deadlift: 3x5 @ 155 lbs", entry_type="planned")]

        logger = WorkoutLogger()
        exercises, notes = logger.parse_freeform("DL 155 3x5", planned_exercises=planned)

        # Verify planned exercises were included in prompt
        call_args = mock_generate_completion.call_args
        user_message = call_args[0][1]
        assert "Deadlift" in user_message

    @patch("services.workout_logger.SessionRepository")
    @patch("services.workout_logger.ExerciseRepository")
    @patch("services.workout_logger.ProfileRepository")
    def test_complete_session_updates_status(
        self,
        mock_profile_repo_class,
        mock_exercise_repo_class,
        mock_session_repo_class,
    ):
        mock_session = WorkoutSession(
            id=1,
            date=date(2024, 1, 15),
            status="planned",
            title="Test Workout"
        )

        mock_session_repo = Mock()
        mock_session_repo.get_by_id.return_value = mock_session
        mock_session_repo_class.return_value = mock_session_repo

        mock_exercise_repo = Mock()
        mock_exercise_repo_class.return_value = mock_exercise_repo

        mock_profile_repo_class.return_value = Mock()

        actual_exercises = [ExerciseEntry(text="Squat: 3x5 @ 155 lbs")]

        logger = WorkoutLogger()
        result = logger.complete_session(
            session_id=1,
            actual_exercises=actual_exercises,
            notes="Good workout",
            duration=45
        )

        assert result.status == "completed"
        assert result.notes == "Good workout"
        assert result.duration_minutes == 45
        assert result.completed_at is not None
        mock_session_repo.update.assert_called_once()
        mock_exercise_repo.delete_by_session_and_type.assert_called_once_with(1, "actual")
        mock_exercise_repo.bulk_create.assert_called_once()

    @patch("services.workout_logger.SessionRepository")
    @patch("services.workout_logger.ExerciseRepository")
    @patch("services.workout_logger.ProfileRepository")
    def test_create_adhoc_session(
        self,
        mock_profile_repo_class,
        mock_exercise_repo_class,
        mock_session_repo_class,
    ):
        mock_session_repo = Mock()
        mock_session_repo.create.return_value = 42
        mock_session_repo_class.return_value = mock_session_repo

        mock_exercise_repo = Mock()
        mock_exercise_repo_class.return_value = mock_exercise_repo

        mock_profile_repo_class.return_value = Mock()

        actual_exercises = [ExerciseEntry(text="Random exercise")]

        logger = WorkoutLogger()
        result = logger.create_adhoc_session(
            actual_exercises=actual_exercises,
            title="Quick Workout",
            notes="Spontaneous session"
        )

        assert result.id == 42
        assert result.status == "completed"
        assert result.title == "Quick Workout"
        assert result.notes == "Spontaneous session"
        mock_session_repo.create.assert_called_once()
        mock_exercise_repo.bulk_create.assert_called_once()


class TestHistoryService:
    """Tests for HistoryService."""

    @patch("services.history.SessionRepository")
    @patch("services.history.ExerciseRepository")
    def test_get_sessions_returns_all_when_no_filters(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
    ):
        mock_sessions = [
            WorkoutSession(id=1, date=date(2024, 1, 15), status="completed"),
            WorkoutSession(id=2, date=date(2024, 1, 14), status="planned"),
        ]

        mock_session_repo = Mock()
        mock_session_repo.list_by_date_range.return_value = mock_sessions
        mock_session_repo_class.return_value = mock_session_repo

        mock_exercise_repo_class.return_value = Mock()

        service = HistoryService()
        sessions = service.get_sessions()

        assert len(sessions) == 2
        mock_session_repo.list_by_date_range.assert_called_once_with(
            start_date=None,
            end_date=None,
            status=None,
            plan_id=None,
            limit=50,
        )

    @patch("services.history.SessionRepository")
    @patch("services.history.ExerciseRepository")
    def test_get_sessions_filters_by_date_range(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
    ):
        # The filtered result from the repository
        mock_sessions = [
            WorkoutSession(id=2, date=date(2024, 1, 15), status="completed"),
        ]

        mock_session_repo = Mock()
        mock_session_repo.list_by_date_range.return_value = mock_sessions
        mock_session_repo_class.return_value = mock_session_repo

        mock_exercise_repo_class.return_value = Mock()

        service = HistoryService()
        sessions = service.get_sessions(
            start_date=date(2024, 1, 12),
            end_date=date(2024, 1, 18)
        )

        assert len(sessions) == 1
        assert sessions[0].date == date(2024, 1, 15)
        mock_session_repo.list_by_date_range.assert_called_once_with(
            start_date=date(2024, 1, 12),
            end_date=date(2024, 1, 18),
            status=None,
            plan_id=None,
            limit=50,
        )

    @patch("services.history.SessionRepository")
    @patch("services.history.ExerciseRepository")
    def test_get_sessions_filters_by_status(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
    ):
        # The filtered result from the repository
        mock_sessions = [
            WorkoutSession(id=1, date=date(2024, 1, 15), status="completed"),
            WorkoutSession(id=3, date=date(2024, 1, 13), status="completed"),
        ]

        mock_session_repo = Mock()
        mock_session_repo.list_by_date_range.return_value = mock_sessions
        mock_session_repo_class.return_value = mock_session_repo

        mock_exercise_repo_class.return_value = Mock()

        service = HistoryService()
        sessions = service.get_sessions(status="completed")

        assert len(sessions) == 2
        for session in sessions:
            assert session.status == "completed"
        mock_session_repo.list_by_date_range.assert_called_once_with(
            start_date=None,
            end_date=None,
            status="completed",
            plan_id=None,
            limit=50,
        )

    @patch("services.history.SessionRepository")
    @patch("services.history.ExerciseRepository")
    def test_get_session_with_exercises_populates_lists(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
    ):
        mock_session = WorkoutSession(id=1, date=date(2024, 1, 15))

        mock_session_repo = Mock()
        mock_session_repo.get_by_id.return_value = mock_session
        mock_session_repo_class.return_value = mock_session_repo

        mock_exercise_repo = Mock()
        mock_exercise_repo.get_by_session.side_effect = [
            [ExerciseEntry(text="Planned Ex", entry_type="planned")],
            [ExerciseEntry(text="Actual Ex", entry_type="actual")],
        ]
        mock_exercise_repo_class.return_value = mock_exercise_repo

        service = HistoryService()
        session = service.get_session_with_exercises(1)

        assert len(session.planned_exercises) == 1
        assert session.planned_exercises[0].text == "Planned Ex"
        assert len(session.actual_exercises) == 1
        assert session.actual_exercises[0].text == "Actual Ex"

    @patch("services.history.SessionRepository")
    @patch("services.history.ExerciseRepository")
    def test_get_session_with_exercises_returns_none_for_missing(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
    ):
        mock_session_repo = Mock()
        mock_session_repo.get_by_id.return_value = None
        mock_session_repo_class.return_value = mock_session_repo

        mock_exercise_repo_class.return_value = Mock()

        service = HistoryService()
        result = service.get_session_with_exercises(999)

        assert result is None

    @patch("services.history.SessionRepository")
    @patch("services.history.ExerciseRepository")
    def test_export_csv_delegates_to_repository(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
    ):
        mock_session_repo_class.return_value = Mock()

        mock_exercise_repo = Mock()
        mock_exercise_repo.export_all_csv.return_value = "csv,data,here"
        mock_exercise_repo_class.return_value = mock_exercise_repo

        service = HistoryService()
        result = service.export_csv()

        assert result == "csv,data,here"
        mock_exercise_repo.export_all_csv.assert_called_once()


class TestWorkoutLoggerImport:
    """Tests for WorkoutLogger import functionality."""

    @patch("services.workout_logger.generate_completion")
    @patch("services.workout_logger.SessionRepository")
    @patch("services.workout_logger.ExerciseRepository")
    @patch("services.workout_logger.ProfileRepository")
    def test_parse_import_text_returns_single_workout(
        self,
        mock_profile_repo_class,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_generate_completion,
    ):
        mock_session_repo_class.return_value = Mock()
        mock_exercise_repo_class.return_value = Mock()
        mock_profile_repo_class.return_value = Mock()

        mock_generate_completion.return_value = WORKOUT_IMPORT_SINGLE

        logger = WorkoutLogger()
        workouts = logger.parse_import_text("Thursday Jan 15 2025\nDL 3x5 @ 155")

        assert len(workouts) == 1
        assert workouts[0]["date"] == "2025-01-15"
        assert workouts[0]["title"] == "Strength Training"
        assert len(workouts[0]["exercises"]) == 8

    @patch("services.workout_logger.generate_completion")
    @patch("services.workout_logger.SessionRepository")
    @patch("services.workout_logger.ExerciseRepository")
    @patch("services.workout_logger.ProfileRepository")
    def test_parse_import_text_returns_multiple_workouts(
        self,
        mock_profile_repo_class,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_generate_completion,
    ):
        mock_session_repo_class.return_value = Mock()
        mock_exercise_repo_class.return_value = Mock()
        mock_profile_repo_class.return_value = Mock()

        mock_generate_completion.return_value = WORKOUT_IMPORT_MULTIPLE

        logger = WorkoutLogger()
        workouts = logger.parse_import_text("Multiple workouts here...")

        assert len(workouts) == 2
        assert workouts[0]["date"] == "2025-01-15"
        assert workouts[1]["date"] == "2025-01-13"

    @patch("services.workout_logger.generate_completion")
    @patch("services.workout_logger.SessionRepository")
    @patch("services.workout_logger.ExerciseRepository")
    @patch("services.workout_logger.ProfileRepository")
    def test_parse_import_text_includes_estimated_flag(
        self,
        mock_profile_repo_class,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_generate_completion,
    ):
        mock_session_repo_class.return_value = Mock()
        mock_exercise_repo_class.return_value = Mock()
        mock_profile_repo_class.return_value = Mock()

        mock_generate_completion.return_value = WORKOUT_IMPORT_MULTIPLE

        logger = WorkoutLogger()
        workouts = logger.parse_import_text("test")

        assert workouts[0]["duration_estimated"] is True
        assert workouts[1]["duration_estimated"] is False
