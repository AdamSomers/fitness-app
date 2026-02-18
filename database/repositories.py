"""Repository classes using SQLAlchemy ORM."""
from datetime import date, datetime
from typing import Optional, List

from sqlalchemy import desc, func
from sqlalchemy.orm import Session

from .connection import get_db
from .models import (
    User, UserProfileModel, PlanModel, WorkoutSessionModel,
    ExerciseEntryModel, RateLimitEntry,
)
from models.domain import UserProfile, WorkoutSession, ExerciseEntry, Plan


# === Converters (SQLAlchemy model -> domain dataclass) ===

def _profile_to_domain(row: UserProfileModel) -> UserProfile:
    return UserProfile(
        goals=row.goals or "",
        equipment=row.equipment or "",
        injuries=row.injuries or "",
        preferences=row.preferences or "",
    )


def _plan_to_domain(row: PlanModel) -> Plan:
    return Plan(
        id=row.id,
        name=row.name,
        description=row.description or "",
        is_active=bool(row.is_active),
        queued_session_id=row.queued_session_id,
        created_at=row.created_at,
    )


def _session_to_domain(row: WorkoutSessionModel, plan_name: Optional[str] = None) -> WorkoutSession:
    return WorkoutSession(
        id=row.id,
        plan_id=row.plan_id,
        title=row.title,
        date=row.date if isinstance(row.date, date) else date.fromisoformat(str(row.date)),
        status=row.status,
        notes=row.notes,
        duration_minutes=row.duration_minutes,
        user_context=row.user_context,
        llm_reasoning=row.llm_reasoning,
        created_at=row.created_at,
        completed_at=row.completed_at,
        plan_name=plan_name,
    )


def _entry_to_domain(row: ExerciseEntryModel) -> ExerciseEntry:
    return ExerciseEntry(
        id=row.id,
        text=row.text,
        order_index=row.order_index or 0,
        entry_type=row.entry_type or "actual",
    )


class ProfileRepository:
    def __init__(self, user_id: int = 1):
        self.user_id = user_id

    def get(self) -> Optional[UserProfile]:
        db = get_db()
        try:
            row = db.query(UserProfileModel).filter(
                UserProfileModel.user_id == self.user_id
            ).first()
            if row is None:
                return None
            return _profile_to_domain(row)
        finally:
            db.close()

    def upsert(self, profile: UserProfile) -> None:
        db = get_db()
        try:
            row = db.query(UserProfileModel).filter(
                UserProfileModel.user_id == self.user_id
            ).first()
            if row is None:
                row = UserProfileModel(
                    user_id=self.user_id,
                    goals=profile.goals,
                    equipment=profile.equipment,
                    injuries=profile.injuries,
                    preferences=profile.preferences,
                )
                db.add(row)
            else:
                row.goals = profile.goals
                row.equipment = profile.equipment
                row.injuries = profile.injuries
                row.preferences = profile.preferences
                row.updated_at = datetime.utcnow()
            db.commit()
        finally:
            db.close()


class PlanRepository:
    def __init__(self, user_id: int = 1):
        self.user_id = user_id

    def create(self, plan: Plan) -> int:
        db = get_db()
        try:
            row = PlanModel(
                user_id=self.user_id,
                name=plan.name,
                description=plan.description,
                is_active=plan.is_active,
            )
            db.add(row)
            db.commit()
            return row.id
        finally:
            db.close()

    def get_by_id(self, plan_id: int) -> Optional[Plan]:
        db = get_db()
        try:
            row = db.query(PlanModel).filter(
                PlanModel.id == plan_id,
                PlanModel.user_id == self.user_id,
            ).first()
            if row is None:
                return None
            return _plan_to_domain(row)
        finally:
            db.close()

    def list_active(self) -> List[Plan]:
        db = get_db()
        try:
            rows = db.query(PlanModel).filter(
                PlanModel.user_id == self.user_id,
                PlanModel.is_active == True,
            ).order_by(desc(PlanModel.created_at)).all()
            return [_plan_to_domain(r) for r in rows]
        finally:
            db.close()

    def list_all(self) -> List[Plan]:
        db = get_db()
        try:
            rows = db.query(PlanModel).filter(
                PlanModel.user_id == self.user_id,
            ).order_by(desc(PlanModel.is_active), desc(PlanModel.created_at)).all()
            return [_plan_to_domain(r) for r in rows]
        finally:
            db.close()

    def update(self, plan: Plan) -> None:
        db = get_db()
        try:
            row = db.query(PlanModel).filter(
                PlanModel.id == plan.id,
                PlanModel.user_id == self.user_id,
            ).first()
            if row:
                row.name = plan.name
                row.description = plan.description
                row.is_active = plan.is_active
                db.commit()
        finally:
            db.close()

    def archive(self, plan_id: int) -> None:
        db = get_db()
        try:
            row = db.query(PlanModel).filter(
                PlanModel.id == plan_id,
                PlanModel.user_id == self.user_id,
            ).first()
            if row:
                row.is_active = False
                db.commit()
        finally:
            db.close()

    def get_by_name(self, name: str) -> Optional[Plan]:
        db = get_db()
        try:
            row = db.query(PlanModel).filter(
                PlanModel.user_id == self.user_id,
                PlanModel.name == name,
            ).first()
            if row is None:
                return None
            return _plan_to_domain(row)
        finally:
            db.close()

    def queue_workout(self, plan_id: int, session_id: int) -> None:
        db = get_db()
        try:
            row = db.query(PlanModel).filter(
                PlanModel.id == plan_id,
                PlanModel.user_id == self.user_id,
            ).first()
            if row:
                old_session_id = row.queued_session_id
                row.queued_session_id = session_id
                if old_session_id:
                    old_session = db.query(WorkoutSessionModel).filter(
                        WorkoutSessionModel.id == old_session_id
                    ).first()
                    if old_session:
                        db.delete(old_session)
                db.commit()
        finally:
            db.close()

    def clear_queue(self, plan_id: int) -> None:
        db = get_db()
        try:
            row = db.query(PlanModel).filter(
                PlanModel.id == plan_id,
                PlanModel.user_id == self.user_id,
            ).first()
            if row:
                row.queued_session_id = None
                db.commit()
        finally:
            db.close()

    def get_queued_session(self, plan_id: int) -> Optional[WorkoutSession]:
        db = get_db()
        try:
            plan = db.query(PlanModel).filter(
                PlanModel.id == plan_id,
                PlanModel.user_id == self.user_id,
            ).first()
            if not plan or not plan.queued_session_id:
                return None
            session_row = db.query(WorkoutSessionModel).filter(
                WorkoutSessionModel.id == plan.queued_session_id
            ).first()
            if session_row is None:
                return None
            plan_name = None
            if session_row.plan_id:
                p = db.query(PlanModel).filter(PlanModel.id == session_row.plan_id).first()
                if p:
                    plan_name = p.name
            return _session_to_domain(session_row, plan_name=plan_name)
        finally:
            db.close()


class SessionRepository:
    def __init__(self, user_id: int = 1):
        self.user_id = user_id

    def _query_with_plan_name(self, db: Session):
        """Base query that joins plan name."""
        return db.query(
            WorkoutSessionModel,
            PlanModel.name.label("plan_name"),
        ).outerjoin(
            PlanModel,
            WorkoutSessionModel.plan_id == PlanModel.id,
        ).filter(
            WorkoutSessionModel.user_id == self.user_id,
        )

    def create(self, session: WorkoutSession) -> int:
        db = get_db()
        try:
            row = WorkoutSessionModel(
                user_id=self.user_id,
                plan_id=session.plan_id,
                title=session.title,
                date=session.date,
                status=session.status,
                notes=session.notes,
                duration_minutes=session.duration_minutes,
                user_context=session.user_context,
                llm_reasoning=session.llm_reasoning,
                completed_at=session.completed_at,
            )
            db.add(row)
            db.commit()
            return row.id
        finally:
            db.close()

    def get_by_id(self, session_id: int) -> Optional[WorkoutSession]:
        db = get_db()
        try:
            result = self._query_with_plan_name(db).filter(
                WorkoutSessionModel.id == session_id,
            ).first()
            if result is None:
                return None
            row, plan_name = result
            return _session_to_domain(row, plan_name=plan_name)
        finally:
            db.close()

    def get_by_date(self, target_date: date) -> Optional[WorkoutSession]:
        db = get_db()
        try:
            result = self._query_with_plan_name(db).filter(
                WorkoutSessionModel.date == target_date,
            ).order_by(desc(WorkoutSessionModel.created_at)).first()
            if result is None:
                return None
            row, plan_name = result
            return _session_to_domain(row, plan_name=plan_name)
        finally:
            db.close()

    def get_latest_planned(self) -> Optional[WorkoutSession]:
        db = get_db()
        try:
            result = self._query_with_plan_name(db).filter(
                WorkoutSessionModel.status == "planned",
            ).order_by(
                desc(WorkoutSessionModel.date),
                desc(WorkoutSessionModel.created_at),
            ).first()
            if result is None:
                return None
            row, plan_name = result
            return _session_to_domain(row, plan_name=plan_name)
        finally:
            db.close()

    def list_recent(self, limit: int = 30, plan_id: Optional[int] = None) -> List[WorkoutSession]:
        db = get_db()
        try:
            q = self._query_with_plan_name(db)
            if plan_id:
                q = q.filter(WorkoutSessionModel.plan_id == plan_id)
            results = q.order_by(
                desc(WorkoutSessionModel.date),
                desc(WorkoutSessionModel.created_at),
            ).limit(limit).all()
            return [_session_to_domain(row, plan_name=pn) for row, pn in results]
        finally:
            db.close()

    def list_by_date_range(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        status: Optional[str] = None,
        plan_id: Optional[int] = None,
        limit: int = 50,
    ) -> List[WorkoutSession]:
        db = get_db()
        try:
            q = self._query_with_plan_name(db)
            if start_date:
                q = q.filter(WorkoutSessionModel.date >= start_date)
            if end_date:
                q = q.filter(WorkoutSessionModel.date <= end_date)
            if status:
                q = q.filter(WorkoutSessionModel.status == status)
            if plan_id is not None:
                q = q.filter(WorkoutSessionModel.plan_id == plan_id)
            results = q.order_by(
                desc(WorkoutSessionModel.date),
                desc(WorkoutSessionModel.created_at),
            ).limit(limit).all()
            return [_session_to_domain(row, plan_name=pn) for row, pn in results]
        finally:
            db.close()

    def list_completed(self, limit: int = 10, plan_id: Optional[int] = None) -> List[WorkoutSession]:
        db = get_db()
        try:
            q = self._query_with_plan_name(db).filter(
                WorkoutSessionModel.status == "completed",
            )
            if plan_id:
                q = q.filter(WorkoutSessionModel.plan_id == plan_id)
            results = q.order_by(desc(WorkoutSessionModel.date)).limit(limit).all()
            return [_session_to_domain(row, plan_name=pn) for row, pn in results]
        finally:
            db.close()

    def update_status(
        self, session_id: int, status: str, completed_at: Optional[datetime] = None
    ) -> None:
        db = get_db()
        try:
            row = db.query(WorkoutSessionModel).filter(
                WorkoutSessionModel.id == session_id,
                WorkoutSessionModel.user_id == self.user_id,
            ).first()
            if row:
                row.status = status
                row.completed_at = completed_at
                db.commit()
        finally:
            db.close()

    def update(self, session: WorkoutSession) -> None:
        db = get_db()
        try:
            row = db.query(WorkoutSessionModel).filter(
                WorkoutSessionModel.id == session.id,
                WorkoutSessionModel.user_id == self.user_id,
            ).first()
            if row:
                row.plan_id = session.plan_id
                row.title = session.title
                row.status = session.status
                row.notes = session.notes
                row.duration_minutes = session.duration_minutes
                row.user_context = session.user_context
                row.llm_reasoning = session.llm_reasoning
                row.completed_at = session.completed_at
                db.commit()
        finally:
            db.close()

    def get_by_date_and_title(
        self, target_date: date, title: str
    ) -> Optional[WorkoutSession]:
        db = get_db()
        try:
            result = self._query_with_plan_name(db).filter(
                WorkoutSessionModel.date == target_date,
                WorkoutSessionModel.title == title,
            ).first()
            if result is None:
                return None
            row, plan_name = result
            return _session_to_domain(row, plan_name=plan_name)
        finally:
            db.close()

    def delete(self, session_id: int) -> None:
        db = get_db()
        try:
            row = db.query(WorkoutSessionModel).filter(
                WorkoutSessionModel.id == session_id,
                WorkoutSessionModel.user_id == self.user_id,
            ).first()
            if row:
                db.delete(row)
                db.commit()
        finally:
            db.close()

    def get_history_for_llm(self, limit: int = 10, plan_id: Optional[int] = None) -> str:
        sessions = self.list_completed(limit, plan_id)
        if not sessions:
            return "No previous workouts recorded."

        exercise_repo = ExerciseRepository()
        lines = []
        for session in sessions:
            exercises = exercise_repo.get_by_session(session.id, entry_type="actual")
            if not exercises:
                exercises = exercise_repo.get_by_session(session.id, entry_type="planned")

            title_str = session.title or "Workout"
            lines.append(f"## {session.date} - {title_str}")
            if session.notes:
                lines.append(f"Notes: {session.notes}")
            for ex in exercises:
                lines.append(f"- {ex.text}")
            lines.append("")

        return "\n".join(lines)


class ExerciseRepository:
    def bulk_create(
        self, session_id: int, entries: List[ExerciseEntry], entry_type: str = "actual"
    ) -> None:
        db = get_db()
        try:
            for i, entry in enumerate(entries):
                row = ExerciseEntryModel(
                    session_id=session_id,
                    entry_type=entry_type,
                    text=entry.text,
                    order_index=i,
                )
                db.add(row)
            db.commit()
        finally:
            db.close()

    def get_by_session(
        self, session_id: int, entry_type: Optional[str] = None
    ) -> List[ExerciseEntry]:
        db = get_db()
        try:
            q = db.query(ExerciseEntryModel).filter(
                ExerciseEntryModel.session_id == session_id,
            )
            if entry_type:
                q = q.filter(ExerciseEntryModel.entry_type == entry_type)
            rows = q.order_by(ExerciseEntryModel.order_index).all()
            return [_entry_to_domain(r) for r in rows]
        finally:
            db.close()

    def delete_by_session_and_type(self, session_id: int, entry_type: str) -> None:
        db = get_db()
        try:
            db.query(ExerciseEntryModel).filter(
                ExerciseEntryModel.session_id == session_id,
                ExerciseEntryModel.entry_type == entry_type,
            ).delete()
            db.commit()
        finally:
            db.close()

    def export_all_csv(self) -> str:
        db = get_db()
        try:
            rows = db.query(
                WorkoutSessionModel.date,
                PlanModel.name.label("plan_name"),
                WorkoutSessionModel.title,
                WorkoutSessionModel.status,
                WorkoutSessionModel.notes.label("session_notes"),
                WorkoutSessionModel.duration_minutes,
                ExerciseEntryModel.entry_type,
                ExerciseEntryModel.text,
                ExerciseEntryModel.order_index,
            ).outerjoin(
                PlanModel, WorkoutSessionModel.plan_id == PlanModel.id
            ).join(
                ExerciseEntryModel, WorkoutSessionModel.id == ExerciseEntryModel.session_id
            ).order_by(
                desc(WorkoutSessionModel.date),
                ExerciseEntryModel.order_index,
            ).all()

            lines = ["date,plan,title,status,session_notes,duration_minutes,entry_type,exercise"]
            for row in rows:
                exercise_text = (row.text or "").replace(",", ";")
                values = [
                    str(row.date),
                    (row.plan_name or "").replace(",", ";"),
                    (row.title or "").replace(",", ";"),
                    row.status or "",
                    (row.session_notes or "").replace(",", ";"),
                    str(row.duration_minutes or ""),
                    row.entry_type or "",
                    exercise_text,
                ]
                lines.append(",".join(values))
            return "\n".join(lines)
        finally:
            db.close()


class UserRepository:
    def create(self, email: str, password_hash: str) -> User:
        db = get_db()
        try:
            user = User(email=email, password_hash=password_hash)
            db.add(user)
            db.commit()
            db.refresh(user)
            return user
        finally:
            db.close()

    def get_by_email(self, email: str) -> Optional[User]:
        db = get_db()
        try:
            return db.query(User).filter(User.email == email).first()
        finally:
            db.close()

    def get_by_id(self, user_id: int) -> Optional[User]:
        db = get_db()
        try:
            return db.query(User).filter(User.id == user_id).first()
        finally:
            db.close()


class RateLimitRepository:
    def __init__(self, user_id: int):
        self.user_id = user_id

    def count_today(self, endpoint: str) -> int:
        db = get_db()
        try:
            from datetime import date as date_type
            today_start = datetime.combine(date_type.today(), datetime.min.time())
            count = db.query(func.count(RateLimitEntry.id)).filter(
                RateLimitEntry.user_id == self.user_id,
                RateLimitEntry.endpoint == endpoint,
                RateLimitEntry.hit_at >= today_start,
            ).scalar()
            return count or 0
        finally:
            db.close()

    def record_hit(self, endpoint: str) -> None:
        db = get_db()
        try:
            entry = RateLimitEntry(
                user_id=self.user_id,
                endpoint=endpoint,
            )
            db.add(entry)
            db.commit()
        finally:
            db.close()
