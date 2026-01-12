from datetime import datetime, date
from typing import List, Optional

from database.repositories import SessionRepository, ExerciseRepository
from llm.client import generate_completion
from llm.prompts import build_parsing_prompt, build_feedback_prompt
from llm.parsers import parse_workout_log
from models.domain import WorkoutSession, ExerciseEntry, UserProfile
from database.repositories import ProfileRepository


class WorkoutLogger:
    def __init__(self):
        self.session_repo = SessionRepository()
        self.exercise_repo = ExerciseRepository()
        self.profile_repo = ProfileRepository()

    def parse_freeform(
        self, text: str, planned_exercises: Optional[List[ExerciseEntry]] = None
    ) -> List[ExerciseEntry]:
        if planned_exercises:
            planned_str = "\n".join(
                f"- {ex.name}: {ex.sets}x{ex.reps} @ {ex.weight} {ex.unit}"
                for ex in planned_exercises
            )
        else:
            planned_str = "(No planned workout - this is an ad-hoc log)"

        system, user_message = build_parsing_prompt(text, planned_str)
        response = generate_completion(system, user_message)
        return parse_workout_log(response)

    def complete_session(
        self,
        session_id: int,
        actual_exercises: List[ExerciseEntry],
        notes: str = "",
        duration: Optional[int] = None,
    ) -> WorkoutSession:
        self.exercise_repo.delete_by_session_and_type(session_id, "actual")
        self.exercise_repo.bulk_create(session_id, actual_exercises, entry_type="actual")

        session = self.session_repo.get_by_id(session_id)
        session.status = "completed"
        session.completed_at = datetime.now()
        session.notes = notes if notes else session.notes
        session.duration_minutes = duration
        session.actual_exercises = actual_exercises

        self.session_repo.update(session)
        return session

    def create_adhoc_session(
        self,
        actual_exercises: List[ExerciseEntry],
        title: str = "Workout",
        plan_id: Optional[int] = None,
        notes: str = "",
        duration: Optional[int] = None,
        workout_date: Optional[date] = None,
    ) -> WorkoutSession:
        """Create a new completed session without a prior planned workout."""
        session = WorkoutSession(
            date=workout_date or date.today(),
            plan_id=plan_id,
            title=title,
            status="completed",
            notes=notes,
            duration_minutes=duration,
            completed_at=datetime.now(),
            actual_exercises=actual_exercises,
        )

        session_id = self.session_repo.create(session)
        session.id = session_id
        self.exercise_repo.bulk_create(session_id, actual_exercises, entry_type="actual")

        return session

    def generate_feedback(self, session: WorkoutSession) -> str:
        profile = self.profile_repo.get() or UserProfile()
        planned = self.exercise_repo.get_by_session(session.id, entry_type="planned")
        actual = self.exercise_repo.get_by_session(session.id, entry_type="actual")

        system, user_message = build_feedback_prompt(
            profile=profile,
            planned=planned,
            actual=actual,
            notes=session.notes or "",
        )

        return generate_completion(system, user_message, max_tokens=500)
