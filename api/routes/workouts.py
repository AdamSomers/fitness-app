"""Workout generation and logging endpoints."""
from datetime import date, datetime
from typing import Optional, List

from fastapi import APIRouter, HTTPException, Depends

from database.repositories import (
    ProfileRepository,
    SessionRepository,
    ExerciseRepository,
    PlanRepository,
)
from services.workout_generator import WorkoutGenerator
from services.workout_logger import WorkoutLogger
from models.domain import ExerciseEntry, WorkoutSession
from api.schemas import (
    GenerateRequest,
    GenerateResponse,
    QueueRequest,
    SessionResponse,
    ExerciseSchema,
    ParseLogRequest,
    ParseLogResponse,
    CompleteSessionRequest,
    AdhocSessionRequest,
    FeedbackRequest,
    ParseImportRequest,
    ParseImportResponse,
    ImportWorkoutsRequest,
)
from api.auth import get_current_user_id
from api.rate_limit import check_rate_limit

router = APIRouter(tags=["workouts"])


def _session_to_response(
    session: WorkoutSession,
    planned: Optional[List[ExerciseEntry]] = None,
    actual: Optional[List[ExerciseEntry]] = None,
) -> SessionResponse:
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
            ) for e in (planned or session.planned_exercises)
        ],
        actual_exercises=[
            ExerciseSchema(
                text=e.text, order_index=e.order_index,
                entry_type=e.entry_type, id=e.id
            ) for e in (actual or session.actual_exercises)
        ],
    )


@router.post("/workouts/generate", response_model=GenerateResponse)
def generate_workout(req: GenerateRequest, user_id: int = Depends(get_current_user_id)):
    check_rate_limit(user_id, "workouts/generate")
    generator = WorkoutGenerator(user_id=user_id)
    session = generator.generate(plan_id=req.plan_id, user_context=req.user_context)
    return GenerateResponse(
        title=session.title or "Workout",
        reasoning=session.llm_reasoning or "",
        exercises=[ex.text for ex in session.planned_exercises],
        plan_id=req.plan_id,
    )


@router.post("/workouts/queue", response_model=SessionResponse)
def queue_workout(req: QueueRequest, user_id: int = Depends(get_current_user_id)):
    generator = WorkoutGenerator(user_id=user_id)
    plan_repo = PlanRepository(user_id=user_id)

    plan = plan_repo.get_by_id(req.plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")

    exercises = [
        ExerciseEntry(text=text, entry_type="planned", order_index=i)
        for i, text in enumerate(req.exercises)
    ]

    session = WorkoutSession(
        date=date.today(),
        plan_id=req.plan_id,
        title=req.title,
        status="planned",
        user_context=req.user_context or None,
        llm_reasoning=req.reasoning or None,
        planned_exercises=exercises,
    )

    session_id = generator.save_session(session)
    plan_repo.queue_workout(req.plan_id, session_id)

    session_repo = SessionRepository(user_id=user_id)
    exercise_repo = ExerciseRepository()
    saved = session_repo.get_by_id(session_id)
    planned = exercise_repo.get_by_session(session_id, "planned")
    return _session_to_response(saved, planned=planned)


@router.get("/workouts/{session_id}", response_model=SessionResponse)
def get_workout(session_id: int, user_id: int = Depends(get_current_user_id)):
    session_repo = SessionRepository(user_id=user_id)
    exercise_repo = ExerciseRepository()

    session = session_repo.get_by_id(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    planned = exercise_repo.get_by_session(session_id, "planned")
    actual = exercise_repo.get_by_session(session_id, "actual")
    return _session_to_response(session, planned=planned, actual=actual)


@router.get("/workouts/queued/{plan_id}", response_model=Optional[SessionResponse])
def get_queued_workout(plan_id: int, user_id: int = Depends(get_current_user_id)):
    plan_repo = PlanRepository(user_id=user_id)
    exercise_repo = ExerciseRepository()

    session = plan_repo.get_queued_session(plan_id)
    if session is None:
        return None

    planned = exercise_repo.get_by_session(session.id, "planned")
    actual = exercise_repo.get_by_session(session.id, "actual")
    return _session_to_response(session, planned=planned, actual=actual)


@router.post("/workouts/parse", response_model=ParseLogResponse)
def parse_workout_log(req: ParseLogRequest, user_id: int = Depends(get_current_user_id)):
    check_rate_limit(user_id, "workouts/parse")
    logger = WorkoutLogger(user_id=user_id)
    planned = [
        ExerciseEntry(text=text, entry_type="planned")
        for text in req.planned_exercises
    ] if req.planned_exercises else None

    exercises, notes = logger.parse_freeform(req.text, planned)
    return ParseLogResponse(
        exercises=[ex.text for ex in exercises],
        notes=notes,
    )


@router.post("/workouts/{session_id}/complete", response_model=SessionResponse)
def complete_workout(session_id: int, req: CompleteSessionRequest, user_id: int = Depends(get_current_user_id)):
    logger = WorkoutLogger(user_id=user_id)
    exercise_repo = ExerciseRepository()

    session_repo = SessionRepository(user_id=user_id)
    session = session_repo.get_by_id(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    exercises = [
        ExerciseEntry(text=text, entry_type="actual", order_index=i)
        for i, text in enumerate(req.exercises)
    ]

    completed = logger.complete_session(
        session_id,
        exercises,
        notes=req.notes,
        duration=req.duration_minutes,
    )

    # Clear queue for this plan
    if completed.plan_id:
        plan_repo = PlanRepository(user_id=user_id)
        plan_repo.clear_queue(completed.plan_id)

    planned = exercise_repo.get_by_session(session_id, "planned")
    actual = exercise_repo.get_by_session(session_id, "actual")
    return _session_to_response(completed, planned=planned, actual=actual)


@router.post("/workouts/adhoc", response_model=SessionResponse)
def create_adhoc_workout(req: AdhocSessionRequest, user_id: int = Depends(get_current_user_id)):
    logger = WorkoutLogger(user_id=user_id)
    exercise_repo = ExerciseRepository()

    exercises = [
        ExerciseEntry(text=text, entry_type="actual", order_index=i)
        for i, text in enumerate(req.exercises)
    ]

    workout_date = None
    if req.date:
        workout_date = date.fromisoformat(req.date)

    session = logger.create_adhoc_session(
        exercises,
        title=req.title,
        plan_id=req.plan_id,
        notes=req.notes,
        duration=req.duration_minutes,
        workout_date=workout_date,
    )

    planned = exercise_repo.get_by_session(session.id, "planned")
    actual = exercise_repo.get_by_session(session.id, "actual")
    return _session_to_response(session, planned=planned, actual=actual)


@router.post("/workouts/feedback")
def generate_feedback(req: FeedbackRequest, user_id: int = Depends(get_current_user_id)):
    logger = WorkoutLogger(user_id=user_id)
    session_repo = SessionRepository(user_id=user_id)

    session = session_repo.get_by_id(req.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")

    feedback = logger.generate_feedback(session)
    return {"feedback": feedback}


@router.delete("/workouts/{session_id}")
def delete_workout(session_id: int, user_id: int = Depends(get_current_user_id)):
    session_repo = SessionRepository(user_id=user_id)
    session = session_repo.get_by_id(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    session_repo.delete(session_id)
    return {"status": "deleted"}


@router.post("/workouts/parse-import", response_model=ParseImportResponse)
def parse_import_text(req: ParseImportRequest, user_id: int = Depends(get_current_user_id)):
    logger = WorkoutLogger(user_id=user_id)
    workouts = logger.parse_import_text(req.text)
    return ParseImportResponse(workouts=workouts)


@router.post("/workouts/import-batch")
def import_workouts_batch(req: ImportWorkoutsRequest, user_id: int = Depends(get_current_user_id)):
    logger = WorkoutLogger(user_id=user_id)
    imported = 0
    errors = []

    for w in req.workouts:
        try:
            exercises = [
                ExerciseEntry(text=ex, entry_type="actual")
                for ex in w.get("exercises", [])
            ]
            workout_date = date.fromisoformat(w["date"]) if w.get("date") else date.today()

            logger.create_adhoc_session(
                actual_exercises=exercises,
                title=w.get("title", "Workout"),
                plan_id=req.plan_id,
                notes=w.get("notes", ""),
                duration=w.get("duration_minutes"),
                workout_date=workout_date,
            )
            imported += 1
        except Exception as e:
            errors.append(str(e))

    return {"imported": imported, "errors": errors}
