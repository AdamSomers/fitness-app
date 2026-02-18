"""Dev tools endpoints."""
from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, Depends

from database.repositories import (
    ProfileRepository,
    PlanRepository,
    SessionRepository,
    ExerciseRepository,
)
from services.data_transfer import DataTransferService
from llm.client import generate_completion
from llm.prompts import build_generation_prompt
from llm.parsers import parse_workout_plan
from models.domain import WorkoutSession, ExerciseEntry
from api.schemas import (
    ImportRequest,
    ImportValidateRequest,
    ImportValidateResponse,
    ImportResultResponse,
    ConflictResponse,
    SimulateRequest,
    SimulateResponse,
    SimulateWorkout,
)
from api.auth import get_current_user_id
from api.rate_limit import check_rate_limit

router = APIRouter(prefix="/dev", tags=["dev"])


@router.post("/export")
def export_data(user_id: int = Depends(get_current_user_id)):
    service = DataTransferService(user_id=user_id)
    json_str = service.export_all()
    return {"data": json_str}


@router.post("/validate-import", response_model=ImportValidateResponse)
def validate_import(req: ImportValidateRequest, user_id: int = Depends(get_current_user_id)):
    service = DataTransferService(user_id=user_id)
    import json
    json_str = json.dumps(req.data)
    data, errors = service.validate_import_file(json_str)

    conflicts = []
    if not errors:
        raw_conflicts = service.detect_conflicts(data)
        conflicts = [
            ConflictResponse(
                entity_type=c.entity_type,
                existing_name=c.existing_name,
                imported_name=c.imported_name,
                existing_data=c.existing_data,
                imported_data=c.imported_data,
            )
            for c in raw_conflicts
        ]

    summary = {}
    if not errors:
        summary = {
            "has_profile": bool(data.get("profile")),
            "plans_count": len(data.get("plans", [])),
            "sessions_count": len(data.get("sessions", [])),
            "conflicts_count": len(conflicts),
        }

    return ImportValidateResponse(
        valid=len(errors) == 0,
        errors=errors,
        conflicts=conflicts,
        summary=summary,
    )


@router.post("/import", response_model=ImportResultResponse)
def import_data(req: ImportRequest, user_id: int = Depends(get_current_user_id)):
    service = DataTransferService(user_id=user_id)
    result = service.import_data(req.data, req.conflict_resolutions)
    return ImportResultResponse(
        profiles_imported=result.profiles_imported,
        plans_imported=result.plans_imported,
        plans_skipped=result.plans_skipped,
        sessions_imported=result.sessions_imported,
        sessions_skipped=result.sessions_skipped,
        exercises_imported=result.exercises_imported,
        errors=result.errors,
    )


@router.post("/simulate", response_model=SimulateResponse)
def simulate_rollout(req: SimulateRequest, user_id: int = Depends(get_current_user_id)):
    check_rate_limit(user_id, "dev/simulate")
    profile_repo = ProfileRepository(user_id=user_id)
    plan_repo = PlanRepository(user_id=user_id)
    session_repo = SessionRepository(user_id=user_id)

    profile = profile_repo.get()
    if not profile:
        raise HTTPException(status_code=400, detail="Profile not set up")

    plan = plan_repo.get_by_id(req.plan_id)
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    start = date.fromisoformat(req.start_date) if req.start_date else date.today()
    current_date = start
    simulated_history = []
    workouts = []

    for i in range(req.num_workouts):
        if simulated_history:
            history_lines = []
            for past in simulated_history:
                history_lines.append(f"## {past['date']} - {past['title']}")
                for ex in past["exercises"]:
                    history_lines.append(f"- {ex}")
                history_lines.append("")
            history_str = "\n".join(history_lines)
        else:
            history_str = session_repo.get_history_for_llm(
                limit=10, plan_id=req.plan_id
            )

        system, user_msg = build_generation_prompt(
            profile=profile,
            plan=plan,
            history=history_str,
            user_context="",
            today=current_date,
        )

        response = generate_completion(system, user_msg, max_tokens=2000)
        exercises, reasoning, title = parse_workout_plan(response)

        workout = {
            "date": current_date.isoformat(),
            "title": title,
            "reasoning": reasoning,
            "exercises": [ex.text for ex in exercises],
        }

        workouts.append(SimulateWorkout(**workout))
        simulated_history.append(workout)
        current_date += timedelta(days=1)

    return SimulateResponse(workouts=workouts)
