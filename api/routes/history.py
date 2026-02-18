"""History endpoints."""
from datetime import date
from typing import Optional, List

from fastapi import APIRouter

from database.repositories import ExerciseRepository
from services.history import HistoryService
from api.schemas import SessionResponse, ExerciseSchema

router = APIRouter(tags=["history"])


def _session_to_response(session, planned=None, actual=None):
    return SessionResponse(
        id=session.id,
        plan_id=session.plan_id,
        plan_name=session.plan_name,
        title=session.title,
        date=session.date.isoformat(),
        status=session.status,
        notes=session.notes,
        duration_minutes=session.duration_minutes,
        user_context=session.user_context,
        llm_reasoning=session.llm_reasoning,
        created_at=session.created_at.isoformat() if session.created_at else None,
        completed_at=session.completed_at.isoformat() if session.completed_at else None,
        planned_exercises=[
            ExerciseSchema(
                text=e.text, order_index=e.order_index,
                entry_type=e.entry_type, id=e.id
            ) for e in (planned or [])
        ],
        actual_exercises=[
            ExerciseSchema(
                text=e.text, order_index=e.order_index,
                entry_type=e.entry_type, id=e.id
            ) for e in (actual or [])
        ],
    )


@router.get("/history", response_model=List[SessionResponse])
def get_history(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    status: Optional[str] = None,
    plan_id: Optional[int] = None,
    limit: int = 50,
):
    history_service = HistoryService()
    exercise_repo = ExerciseRepository()

    start = date.fromisoformat(start_date) if start_date else None
    end = date.fromisoformat(end_date) if end_date else None

    sessions = history_service.get_sessions(
        start_date=start,
        end_date=end,
        status=status,
        plan_id=plan_id,
        limit=limit,
    )

    result = []
    for session in sessions:
        planned = exercise_repo.get_by_session(session.id, "planned")
        actual = exercise_repo.get_by_session(session.id, "actual")
        result.append(_session_to_response(session, planned=planned, actual=actual))

    return result


@router.get("/history/{session_id}", response_model=SessionResponse)
def get_session_detail(session_id: int):
    history_service = HistoryService()
    session = history_service.get_session_with_exercises(session_id)
    if session is None:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Session not found")
    return _session_to_response(
        session,
        planned=session.planned_exercises,
        actual=session.actual_exercises,
    )
