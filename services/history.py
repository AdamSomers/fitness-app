from datetime import date
from typing import Optional, List

from database.repositories import SessionRepository, ExerciseRepository
from models.domain import WorkoutSession


class HistoryService:
    def __init__(self):
        self.session_repo = SessionRepository()
        self.exercise_repo = ExerciseRepository()

    def get_sessions(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        status: Optional[str] = None,
        plan_id: Optional[int] = None,
        limit: int = 50,
    ) -> List[WorkoutSession]:
        sessions = self.session_repo.list_recent(limit=limit)

        if start_date:
            sessions = [s for s in sessions if s.date >= start_date]
        if end_date:
            sessions = [s for s in sessions if s.date <= end_date]
        if status:
            sessions = [s for s in sessions if s.status == status]
        if plan_id is not None:
            sessions = [s for s in sessions if s.plan_id == plan_id]

        return sessions

    def get_session_with_exercises(self, session_id: int) -> Optional[WorkoutSession]:
        session = self.session_repo.get_by_id(session_id)
        if session:
            session.planned_exercises = self.exercise_repo.get_by_session(
                session_id, entry_type="planned"
            )
            session.actual_exercises = self.exercise_repo.get_by_session(
                session_id, entry_type="actual"
            )
        return session

    def export_csv(self) -> str:
        return self.exercise_repo.export_all_csv()
