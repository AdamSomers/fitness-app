"""Tests for DataTransferService export/import functionality."""
import pytest
import json
from datetime import date, datetime
from unittest.mock import Mock, patch

from models.domain import UserProfile, Plan, WorkoutSession, ExerciseEntry


class TestExport:
    """Tests for export functionality."""

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_export_format_has_version(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile_repo_class.return_value.get.return_value = None
        mock_plan_repo_class.return_value.list_all.return_value = []
        mock_session_repo_class.return_value.list_recent.return_value = []

        service = DataTransferService(user_id=1)
        result = json.loads(service.export_all())

        assert "version" in result
        assert result["version"] == "1.0"
        assert "exported_at" in result

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_export_includes_profile(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile = UserProfile(
            goals="Get strong",
            equipment="Barbell",
            injuries="None",
            preferences="Morning workouts",
        )
        mock_profile_repo_class.return_value.get.return_value = mock_profile
        mock_plan_repo_class.return_value.list_all.return_value = []
        mock_session_repo_class.return_value.list_recent.return_value = []

        service = DataTransferService(user_id=1)
        result = json.loads(service.export_all())

        assert result["profile"] is not None
        assert result["profile"]["goals"] == "Get strong"
        assert result["profile"]["equipment"] == "Barbell"

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_export_includes_all_plans(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_plans = [
            Plan(id=1, name="Strength", description="5x5", is_active=True),
            Plan(id=2, name="Cardio", description="Running", is_active=False),
        ]
        mock_profile_repo_class.return_value.get.return_value = None
        mock_plan_repo_class.return_value.list_all.return_value = mock_plans
        mock_session_repo_class.return_value.list_recent.return_value = []

        service = DataTransferService(user_id=1)
        result = json.loads(service.export_all())

        assert len(result["plans"]) == 2
        assert result["plans"][0]["name"] == "Strength"
        assert result["plans"][1]["name"] == "Cardio"

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_export_includes_sessions_with_exercises(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_session = WorkoutSession(
            id=1,
            date=date(2024, 1, 15),
            plan_name="Strength",
            title="Full Body",
            status="completed",
            notes="Good session",
            duration_minutes=60,
        )
        mock_planned = [ExerciseEntry(text="Squat: 3x5", order_index=0)]
        mock_actual = [ExerciseEntry(text="Squat: 3x5 @ 155", order_index=0)]

        mock_profile_repo_class.return_value.get.return_value = None
        mock_plan_repo_class.return_value.list_all.return_value = []
        mock_session_repo_class.return_value.list_recent.return_value = [mock_session]

        mock_exercise_repo = Mock()
        mock_exercise_repo.get_by_session.side_effect = lambda sid, entry_type: (
            mock_planned if entry_type == "planned" else mock_actual
        )
        mock_exercise_repo_class.return_value = mock_exercise_repo

        service = DataTransferService(user_id=1)
        result = json.loads(service.export_all())

        assert len(result["sessions"]) == 1
        session = result["sessions"][0]
        assert session["date"] == "2024-01-15"
        assert session["title"] == "Full Body"
        assert session["plan_name"] == "Strength"
        assert len(session["planned_exercises"]) == 1
        assert len(session["actual_exercises"]) == 1

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_export_empty_database_returns_valid_json(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile_repo_class.return_value.get.return_value = None
        mock_plan_repo_class.return_value.list_all.return_value = []
        mock_session_repo_class.return_value.list_recent.return_value = []

        service = DataTransferService(user_id=1)
        result = json.loads(service.export_all())

        assert result["profile"] is None
        assert result["plans"] == []
        assert result["sessions"] == []


class TestValidateImport:
    """Tests for import validation."""

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_rejects_invalid_json(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        service = DataTransferService(user_id=1)
        data, errors = service.validate_import_file("not valid json {{{")

        assert len(errors) > 0
        assert "Invalid JSON" in errors[0]

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_rejects_missing_version(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        service = DataTransferService(user_id=1)
        data, errors = service.validate_import_file('{"profile": null, "plans": []}')

        assert len(errors) > 0
        assert "version" in errors[0].lower()

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_accepts_valid_import_file(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        valid_json = json.dumps({
            "version": "1.0",
            "exported_at": "2024-01-15T10:00:00",
            "profile": None,
            "plans": [],
            "sessions": [],
        })

        service = DataTransferService(user_id=1)
        data, errors = service.validate_import_file(valid_json)

        assert len(errors) == 0
        assert data["version"] == "1.0"


class TestDetectConflicts:
    """Tests for conflict detection."""

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_detects_profile_conflict(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile_repo_class.return_value.get.return_value = UserProfile(goals="Existing")
        mock_plan_repo_class.return_value.list_all.return_value = []

        service = DataTransferService(user_id=1)
        data = {
            "profile": {"goals": "Imported", "equipment": "", "injuries": "", "preferences": ""},
            "plans": [],
            "sessions": [],
        }
        conflicts = service.detect_conflicts(data)

        assert len(conflicts) == 1
        assert conflicts[0].entity_type == "profile"

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_detects_plan_conflict_by_name(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile_repo_class.return_value.get.return_value = None
        mock_plan_repo_class.return_value.list_all.return_value = [
            Plan(id=1, name="Strength Training"),
        ]

        service = DataTransferService(user_id=1)
        data = {
            "profile": None,
            "plans": [{"name": "Strength Training", "description": "New version"}],
            "sessions": [],
        }
        conflicts = service.detect_conflicts(data)

        assert len(conflicts) == 1
        assert conflicts[0].entity_type == "plan"
        assert conflicts[0].existing_name == "Strength Training"

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_detects_session_conflict_by_date_and_title(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile_repo_class.return_value.get.return_value = None
        mock_plan_repo_class.return_value.list_all.return_value = []

        mock_session_repo = Mock()
        mock_session_repo.get_by_date_and_title.return_value = WorkoutSession(
            id=1, date=date(2024, 1, 15), title="Full Body"
        )
        mock_session_repo_class.return_value = mock_session_repo

        service = DataTransferService(user_id=1)
        data = {
            "profile": None,
            "plans": [],
            "sessions": [{"date": "2024-01-15", "title": "Full Body"}],
        }
        conflicts = service.detect_conflicts(data)

        assert len(conflicts) == 1
        assert conflicts[0].entity_type == "session"

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_no_conflicts_on_empty_database(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile_repo_class.return_value.get.return_value = None
        mock_plan_repo_class.return_value.list_all.return_value = []
        mock_session_repo_class.return_value.get_by_date_and_title.return_value = None

        service = DataTransferService(user_id=1)
        data = {
            "profile": {"goals": "Test"},
            "plans": [{"name": "New Plan"}],
            "sessions": [{"date": "2024-01-15", "title": "Workout"}],
        }
        conflicts = service.detect_conflicts(data)

        assert len(conflicts) == 0


class TestImportData:
    """Tests for import data functionality."""

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_imports_profile(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile_repo = Mock()
        mock_profile_repo.get.return_value = None
        mock_profile_repo_class.return_value = mock_profile_repo
        mock_plan_repo_class.return_value.list_all.return_value = []

        service = DataTransferService(user_id=1)
        data = {
            "profile": {"goals": "Get strong", "equipment": "Barbell", "injuries": "", "preferences": ""},
            "plans": [],
            "sessions": [],
        }
        result = service.import_data(data, {})

        assert result.profiles_imported == 1
        mock_profile_repo.upsert.assert_called_once()

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_imports_plans(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile_repo_class.return_value.get.return_value = None

        mock_plan_repo = Mock()
        mock_plan_repo.list_all.return_value = []
        mock_plan_repo.get_by_name.return_value = None
        mock_plan_repo.create.return_value = 1
        mock_plan_repo_class.return_value = mock_plan_repo

        service = DataTransferService(user_id=1)
        data = {
            "profile": None,
            "plans": [{"name": "Strength", "description": "5x5", "is_active": True}],
            "sessions": [],
        }
        result = service.import_data(data, {})

        assert result.plans_imported == 1
        mock_plan_repo.create.assert_called_once()

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_imports_sessions_with_exercises(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile_repo_class.return_value.get.return_value = None
        mock_plan_repo_class.return_value.list_all.return_value = []
        mock_plan_repo_class.return_value.get_by_name.return_value = None

        mock_session_repo = Mock()
        mock_session_repo.get_by_date_and_title.return_value = None
        mock_session_repo.create.return_value = 1
        mock_session_repo_class.return_value = mock_session_repo

        mock_exercise_repo = Mock()
        mock_exercise_repo_class.return_value = mock_exercise_repo

        service = DataTransferService(user_id=1)
        data = {
            "profile": None,
            "plans": [],
            "sessions": [{
                "date": "2024-01-15",
                "title": "Full Body",
                "status": "completed",
                "planned_exercises": [{"text": "Squat", "order_index": 0}],
                "actual_exercises": [{"text": "Squat: 3x5", "order_index": 0}],
            }],
        }
        result = service.import_data(data, {})

        assert result.sessions_imported == 1
        assert result.exercises_imported == 2
        mock_session_repo.create.assert_called_once()
        assert mock_exercise_repo.bulk_create.call_count == 2

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_links_sessions_to_plans_by_name(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile_repo_class.return_value.get.return_value = None

        mock_plan_repo = Mock()
        mock_plan_repo.list_all.return_value = []
        mock_plan_repo.get_by_name.return_value = Plan(id=5, name="Strength")
        mock_plan_repo.create.return_value = 5
        mock_plan_repo_class.return_value = mock_plan_repo

        mock_session_repo = Mock()
        mock_session_repo.get_by_date_and_title.return_value = None
        mock_session_repo.create.return_value = 1
        mock_session_repo_class.return_value = mock_session_repo

        mock_exercise_repo_class.return_value = Mock()

        service = DataTransferService(user_id=1)
        data = {
            "profile": None,
            "plans": [{"name": "Strength", "description": "5x5"}],
            "sessions": [{
                "date": "2024-01-15",
                "title": "Workout",
                "plan_name": "Strength",
                "status": "completed",
                "planned_exercises": [],
                "actual_exercises": [],
            }],
        }
        result = service.import_data(data, {})

        # Verify session was created with correct plan_id
        create_call = mock_session_repo.create.call_args
        session_arg = create_call[0][0]
        assert session_arg.plan_id == 5

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_skip_resolution_preserves_existing(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile_repo = Mock()
        mock_profile_repo.get.return_value = UserProfile(goals="Existing")
        mock_profile_repo_class.return_value = mock_profile_repo
        mock_plan_repo_class.return_value.list_all.return_value = []

        service = DataTransferService(user_id=1)
        data = {
            "profile": {"goals": "Imported"},
            "plans": [],
            "sessions": [],
        }
        result = service.import_data(data, {"profile": "skip"})

        assert result.profiles_imported == 0
        mock_profile_repo.upsert.assert_not_called()

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_overwrite_resolution_replaces_data(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        mock_profile_repo = Mock()
        mock_profile_repo.get.return_value = UserProfile(goals="Existing")
        mock_profile_repo_class.return_value = mock_profile_repo
        mock_plan_repo_class.return_value.list_all.return_value = []

        service = DataTransferService(user_id=1)
        data = {
            "profile": {"goals": "Imported", "equipment": "", "injuries": "", "preferences": ""},
            "plans": [],
            "sessions": [],
        }
        result = service.import_data(data, {"profile": "overwrite"})

        assert result.profiles_imported == 1
        mock_profile_repo.upsert.assert_called_once()

    @patch("services.data_transfer.ProfileRepository")
    @patch("services.data_transfer.PlanRepository")
    @patch("services.data_transfer.SessionRepository")
    @patch("services.data_transfer.ExerciseRepository")
    def test_import_on_blank_database(
        self,
        mock_exercise_repo_class,
        mock_session_repo_class,
        mock_plan_repo_class,
        mock_profile_repo_class,
    ):
        from services.data_transfer import DataTransferService

        # All repos return empty/None
        mock_profile_repo = Mock()
        mock_profile_repo.get.return_value = None
        mock_profile_repo_class.return_value = mock_profile_repo

        mock_plan_repo = Mock()
        mock_plan_repo.list_all.return_value = []
        mock_plan_repo.get_by_name.return_value = None
        mock_plan_repo.create.return_value = 1
        mock_plan_repo_class.return_value = mock_plan_repo

        mock_session_repo = Mock()
        mock_session_repo.get_by_date_and_title.return_value = None
        mock_session_repo.create.return_value = 1
        mock_session_repo_class.return_value = mock_session_repo

        mock_exercise_repo = Mock()
        mock_exercise_repo_class.return_value = mock_exercise_repo

        service = DataTransferService(user_id=1)
        data = {
            "profile": {"goals": "Test", "equipment": "", "injuries": "", "preferences": ""},
            "plans": [{"name": "Plan 1", "description": "Desc"}],
            "sessions": [{
                "date": "2024-01-15",
                "title": "Workout",
                "status": "completed",
                "planned_exercises": [],
                "actual_exercises": [{"text": "Squat", "order_index": 0}],
            }],
        }
        result = service.import_data(data, {})

        assert result.profiles_imported == 1
        assert result.plans_imported == 1
        assert result.sessions_imported == 1
        assert result.exercises_imported == 1
        assert len(result.errors) == 0
