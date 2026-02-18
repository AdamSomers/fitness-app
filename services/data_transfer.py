"""Service for exporting and importing all app data."""
import json
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import List, Dict, Optional, Tuple, Any

from database.repositories import (
    ProfileRepository,
    PlanRepository,
    SessionRepository,
    ExerciseRepository,
)
from models.domain import UserProfile, Plan, WorkoutSession, ExerciseEntry

EXPORT_VERSION = "1.0"


@dataclass
class ConflictItem:
    """Represents a detected conflict during import."""

    entity_type: str  # "profile", "plan", "session"
    existing_name: str
    imported_name: str
    existing_data: Dict[str, Any]
    imported_data: Dict[str, Any]


@dataclass
class ImportResult:
    """Result of an import operation."""

    profiles_imported: int = 0
    plans_imported: int = 0
    plans_skipped: int = 0
    sessions_imported: int = 0
    sessions_skipped: int = 0
    exercises_imported: int = 0
    errors: List[str] = field(default_factory=list)


class DataTransferService:
    """Handles export and import of all app data."""

    def __init__(self, user_id: int):
        self.profile_repo = ProfileRepository(user_id=user_id)
        self.plan_repo = PlanRepository(user_id=user_id)
        self.session_repo = SessionRepository(user_id=user_id)
        self.exercise_repo = ExerciseRepository()

    # === EXPORT METHODS ===

    def export_all(self) -> str:
        """Export all data as JSON string."""
        data = {
            "version": EXPORT_VERSION,
            "exported_at": datetime.now().isoformat(),
            "profile": self._export_profile(),
            "plans": self._export_plans(),
            "sessions": self._export_sessions(),
        }
        return json.dumps(data, indent=2, default=str)

    def _export_profile(self) -> Optional[Dict[str, Any]]:
        """Export user profile."""
        profile = self.profile_repo.get()
        if not profile:
            return None
        return {
            "goals": profile.goals,
            "equipment": profile.equipment,
            "injuries": profile.injuries,
            "preferences": profile.preferences,
        }

    def _export_plans(self) -> List[Dict[str, Any]]:
        """Export all plans."""
        plans = self.plan_repo.list_all()
        return [
            {
                "name": p.name,
                "description": p.description,
                "is_active": p.is_active,
                "created_at": p.created_at.isoformat() if p.created_at else None,
            }
            for p in plans
        ]

    def _export_sessions(self) -> List[Dict[str, Any]]:
        """Export all sessions with their exercises."""
        sessions = self.session_repo.list_recent(limit=10000)
        result = []
        for session in sessions:
            planned = self.exercise_repo.get_by_session(session.id, "planned")
            actual = self.exercise_repo.get_by_session(session.id, "actual")

            result.append({
                "date": session.date.isoformat(),
                "plan_name": session.plan_name,
                "title": session.title,
                "status": session.status,
                "notes": session.notes,
                "duration_minutes": session.duration_minutes,
                "user_context": session.user_context,
                "llm_reasoning": session.llm_reasoning,
                "created_at": session.created_at.isoformat() if session.created_at else None,
                "completed_at": session.completed_at.isoformat() if session.completed_at else None,
                "planned_exercises": [
                    {"text": e.text, "order_index": e.order_index} for e in planned
                ],
                "actual_exercises": [
                    {"text": e.text, "order_index": e.order_index} for e in actual
                ],
            })
        return result

    # === IMPORT METHODS ===

    def validate_import_file(self, json_str: str) -> Tuple[Dict[str, Any], List[str]]:
        """Parse and validate import file. Returns (data, errors)."""
        errors = []
        try:
            data = json.loads(json_str)
        except json.JSONDecodeError as e:
            return {}, [f"Invalid JSON: {e}"]

        if "version" not in data:
            errors.append("Missing version field")
        if "sessions" in data and not isinstance(data.get("sessions"), list):
            errors.append("Sessions must be a list")
        if "plans" in data and not isinstance(data.get("plans"), list):
            errors.append("Plans must be a list")

        return data, errors

    def detect_conflicts(self, data: Dict[str, Any]) -> List[ConflictItem]:
        """Detect conflicts between import data and existing database."""
        conflicts = []

        # Profile conflict
        if data.get("profile"):
            existing_profile = self.profile_repo.get()
            if existing_profile:
                conflicts.append(ConflictItem(
                    entity_type="profile",
                    existing_name="User Profile",
                    imported_name="User Profile",
                    existing_data={
                        "goals": existing_profile.goals,
                        "equipment": existing_profile.equipment,
                        "injuries": existing_profile.injuries,
                        "preferences": existing_profile.preferences,
                    },
                    imported_data=data["profile"],
                ))

        # Plan conflicts (by name)
        existing_plans = {p.name: p for p in self.plan_repo.list_all()}
        for plan_data in data.get("plans", []):
            plan_name = plan_data.get("name", "")
            if plan_name in existing_plans:
                existing = existing_plans[plan_name]
                conflicts.append(ConflictItem(
                    entity_type="plan",
                    existing_name=plan_name,
                    imported_name=plan_name,
                    existing_data={
                        "name": existing.name,
                        "description": existing.description,
                        "is_active": existing.is_active,
                    },
                    imported_data=plan_data,
                ))

        # Session conflicts (by date + title)
        for session_data in data.get("sessions", []):
            session_date_str = session_data.get("date", "")
            session_title = session_data.get("title", "Workout")
            try:
                session_date = date.fromisoformat(session_date_str)
                existing = self.session_repo.get_by_date_and_title(session_date, session_title)
                if existing:
                    conflicts.append(ConflictItem(
                        entity_type="session",
                        existing_name=f"{session_date_str} - {session_title}",
                        imported_name=f"{session_date_str} - {session_title}",
                        existing_data={
                            "date": existing.date.isoformat(),
                            "title": existing.title,
                            "status": existing.status,
                        },
                        imported_data=session_data,
                    ))
            except ValueError:
                pass  # Invalid date, will be caught during import

        return conflicts

    def import_data(
        self,
        data: Dict[str, Any],
        conflict_resolutions: Dict[str, str],
    ) -> ImportResult:
        """Import data with conflict resolution.

        conflict_resolutions keys are formatted as:
        - "profile" for profile
        - "plan:{name}" for plans
        - "session:{date}:{title}" for sessions

        Values are "overwrite" or "skip".
        """
        result = ImportResult()
        plan_name_to_id: Dict[str, int] = {}

        # Build initial plan name -> ID mapping from existing plans
        for plan in self.plan_repo.list_all():
            plan_name_to_id[plan.name] = plan.id

        # 1. Import profile first
        if data.get("profile"):
            existing_profile = self.profile_repo.get()
            resolution = conflict_resolutions.get("profile", "overwrite")

            if existing_profile is None or resolution == "overwrite":
                try:
                    profile_data = data["profile"]
                    profile = UserProfile(
                        goals=profile_data.get("goals", ""),
                        equipment=profile_data.get("equipment", ""),
                        injuries=profile_data.get("injuries", ""),
                        preferences=profile_data.get("preferences", ""),
                    )
                    self.profile_repo.upsert(profile)
                    result.profiles_imported = 1
                except Exception as e:
                    result.errors.append(f"Error importing profile: {e}")

        # 2. Import plans (needed before sessions for FK)
        for plan_data in data.get("plans", []):
            plan_name = plan_data.get("name", "")
            key = f"plan:{plan_name}"
            resolution = conflict_resolutions.get(key, "overwrite")

            existing = self.plan_repo.get_by_name(plan_name)
            try:
                if existing:
                    if resolution == "overwrite":
                        existing.description = plan_data.get("description", "")
                        existing.is_active = plan_data.get("is_active", True)
                        self.plan_repo.update(existing)
                        plan_name_to_id[plan_name] = existing.id
                        result.plans_imported += 1
                    else:
                        plan_name_to_id[plan_name] = existing.id
                        result.plans_skipped += 1
                else:
                    plan = Plan(
                        name=plan_name,
                        description=plan_data.get("description", ""),
                        is_active=plan_data.get("is_active", True),
                    )
                    plan_id = self.plan_repo.create(plan)
                    plan_name_to_id[plan_name] = plan_id
                    result.plans_imported += 1
            except Exception as e:
                result.errors.append(f"Error importing plan '{plan_name}': {e}")

        # 3. Import sessions with exercises
        for session_data in data.get("sessions", []):
            session_date_str = session_data.get("date", "")
            session_title = session_data.get("title", "Workout")
            key = f"session:{session_date_str}:{session_title}"
            resolution = conflict_resolutions.get(key, "overwrite")

            try:
                session_date = date.fromisoformat(session_date_str)
                existing = self.session_repo.get_by_date_and_title(session_date, session_title)

                if existing:
                    if resolution == "overwrite":
                        # Delete existing and recreate
                        self.session_repo.delete(existing.id)
                    else:
                        result.sessions_skipped += 1
                        continue

                # Look up plan_id by name
                plan_name = session_data.get("plan_name")
                plan_id = plan_name_to_id.get(plan_name) if plan_name else None

                # Parse timestamps
                created_at = None
                if session_data.get("created_at"):
                    try:
                        created_at = datetime.fromisoformat(session_data["created_at"])
                    except ValueError:
                        pass

                completed_at = None
                if session_data.get("completed_at"):
                    try:
                        completed_at = datetime.fromisoformat(session_data["completed_at"])
                    except ValueError:
                        pass

                # Create session
                session = WorkoutSession(
                    date=session_date,
                    plan_id=plan_id,
                    title=session_title,
                    status=session_data.get("status", "completed"),
                    notes=session_data.get("notes", ""),
                    duration_minutes=session_data.get("duration_minutes"),
                    user_context=session_data.get("user_context", ""),
                    llm_reasoning=session_data.get("llm_reasoning", ""),
                    created_at=created_at,
                    completed_at=completed_at,
                )
                session_id = self.session_repo.create(session)
                result.sessions_imported += 1

                # Create exercises
                planned_exercises = session_data.get("planned_exercises", [])
                if planned_exercises:
                    exercises = [
                        ExerciseEntry(
                            text=e.get("text", ""),
                            order_index=e.get("order_index", i),
                        )
                        for i, e in enumerate(planned_exercises)
                    ]
                    self.exercise_repo.bulk_create(session_id, exercises, "planned")
                    result.exercises_imported += len(exercises)

                actual_exercises = session_data.get("actual_exercises", [])
                if actual_exercises:
                    exercises = [
                        ExerciseEntry(
                            text=e.get("text", ""),
                            order_index=e.get("order_index", i),
                        )
                        for i, e in enumerate(actual_exercises)
                    ]
                    self.exercise_repo.bulk_create(session_id, exercises, "actual")
                    result.exercises_imported += len(exercises)

            except Exception as e:
                result.errors.append(f"Error importing session '{session_date_str} - {session_title}': {e}")

        return result
