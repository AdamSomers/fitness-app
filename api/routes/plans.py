"""Plan endpoints."""
from fastapi import APIRouter, HTTPException, Depends

from database.repositories import PlanRepository, ProfileRepository, SessionRepository
from models.domain import Plan, UserProfile
from llm.client import generate_completion, generate_chat_completion
from llm.prompts import (
    build_plan_chat_prompt,
    build_plan_modification_prompt,
    build_plan_extraction_prompt,
    build_example_workouts_prompt,
)
from llm.parsers import parse_plan_data, parse_example_workouts
from api.schemas import (
    PlanCreate,
    PlanUpdate,
    PlanResponse,
    PlanChatRequest,
    PlanChatResponse,
    ExtractPlanRequest,
    ExtractPlanResponse,
    ExampleWorkoutsRequest,
    ExampleWorkoutsResponse,
)
from api.auth import get_current_user_id

router = APIRouter(tags=["plans"])


def _plan_to_response(plan: Plan) -> PlanResponse:
    return PlanResponse(
        id=plan.id,
        name=plan.name,
        description=plan.description,
        is_active=plan.is_active,
        queued_session_id=plan.queued_session_id,
        created_at=plan.created_at.isoformat() if plan.created_at else None,
    )


@router.get("/plans", response_model=list)
def list_plans(active_only: bool = False, user_id: int = Depends(get_current_user_id)):
    repo = PlanRepository(user_id=user_id)
    if active_only:
        plans = repo.list_active()
    else:
        plans = repo.list_all()
    return [_plan_to_response(p) for p in plans]


@router.post("/plans", response_model=PlanResponse)
def create_plan(plan: PlanCreate, user_id: int = Depends(get_current_user_id)):
    repo = PlanRepository(user_id=user_id)
    new_plan = Plan(
        name=plan.name,
        description=plan.description,
        is_active=plan.is_active,
    )
    plan_id = repo.create(new_plan)
    created = repo.get_by_id(plan_id)
    return _plan_to_response(created)


@router.get("/plans/{plan_id}", response_model=PlanResponse)
def get_plan(plan_id: int, user_id: int = Depends(get_current_user_id)):
    repo = PlanRepository(user_id=user_id)
    plan = repo.get_by_id(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    return _plan_to_response(plan)


@router.put("/plans/{plan_id}", response_model=PlanResponse)
def update_plan(plan_id: int, update: PlanUpdate, user_id: int = Depends(get_current_user_id)):
    repo = PlanRepository(user_id=user_id)
    plan = repo.get_by_id(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    if update.name is not None:
        plan.name = update.name
    if update.description is not None:
        plan.description = update.description
    if update.is_active is not None:
        plan.is_active = update.is_active
    repo.update(plan)
    return _plan_to_response(plan)


@router.delete("/plans/{plan_id}")
def archive_plan(plan_id: int, user_id: int = Depends(get_current_user_id)):
    repo = PlanRepository(user_id=user_id)
    plan = repo.get_by_id(plan_id)
    if plan is None:
        raise HTTPException(status_code=404, detail="Plan not found")
    repo.archive(plan_id)
    return {"status": "archived"}


@router.post("/plans/chat", response_model=PlanChatResponse)
def plan_chat(req: PlanChatRequest, user_id: int = Depends(get_current_user_id)):
    profile_repo = ProfileRepository(user_id=user_id)
    plan_repo = PlanRepository(user_id=user_id)
    profile = profile_repo.get() or UserProfile()

    if req.plan_id:
        plan = plan_repo.get_by_id(req.plan_id)
        if plan is None:
            raise HTTPException(status_code=404, detail="Plan not found")
        system, _ = build_plan_modification_prompt(profile, plan, req.messages)
    else:
        system, _ = build_plan_chat_prompt(profile, req.messages)

    response = generate_chat_completion(system, req.messages, max_tokens=1500)
    return PlanChatResponse(reply=response)


@router.post("/plans/extract", response_model=ExtractPlanResponse)
def extract_plan(req: ExtractPlanRequest, user_id: int = Depends(get_current_user_id)):
    system, user_msg = build_plan_extraction_prompt(req.messages)
    response = generate_completion(system, user_msg)
    name, description = parse_plan_data(response)
    return ExtractPlanResponse(name=name, description=description)


@router.post("/plans/examples", response_model=ExampleWorkoutsResponse)
def generate_examples(req: ExampleWorkoutsRequest, user_id: int = Depends(get_current_user_id)):
    profile_repo = ProfileRepository(user_id=user_id)
    profile = profile_repo.get() or UserProfile()
    system, user_msg = build_example_workouts_prompt(
        req.plan_name, req.plan_description, profile
    )
    response = generate_completion(system, user_msg, max_tokens=4000)
    workouts = parse_example_workouts(response)
    return ExampleWorkoutsResponse(workouts=workouts)
