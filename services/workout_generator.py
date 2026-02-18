from datetime import date
from typing import Optional

from database.repositories import ProfileRepository, SessionRepository, ExerciseRepository, PlanRepository
from llm.client import generate_completion
from llm.prompts import build_generation_prompt
from llm.parsers import parse_workout_plan
from models.domain import WorkoutSession, UserProfile, Plan


class WorkoutGenerator:
    def __init__(self, user_id: int):
        self.user_id = user_id
        self.profile_repo = ProfileRepository(user_id=user_id)
        self.session_repo = SessionRepository(user_id=user_id)
        self.exercise_repo = ExerciseRepository()
        self.plan_repo = PlanRepository(user_id=user_id)

    def generate(self, plan_id: Optional[int] = None, user_context: str = "") -> WorkoutSession:
        profile = self.profile_repo.get() or UserProfile()

        # Get plan if specified
        plan = None
        if plan_id:
            plan = self.plan_repo.get_by_id(plan_id)

        # Get history (filtered by plan if specified)
        history = self.session_repo.get_history_for_llm(limit=10, plan_id=plan_id)

        system, user_message = build_generation_prompt(
            profile=profile,
            plan=plan,
            history=history,
            user_context=user_context,
            today=date.today(),
        )

        response = generate_completion(system, user_message)
        exercises, reasoning, title = parse_workout_plan(response)

        session = WorkoutSession(
            date=date.today(),
            plan_id=plan_id,
            title=title,
            status="planned",
            user_context=user_context if user_context else None,
            llm_reasoning=reasoning,
            planned_exercises=exercises,
        )

        return session

    def save_session(self, session: WorkoutSession) -> int:
        session_id = self.session_repo.create(session)
        self.exercise_repo.bulk_create(
            session_id, session.planned_exercises, entry_type="planned"
        )
        return session_id
