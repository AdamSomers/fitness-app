"""Pydantic schemas for the API layer."""
from datetime import date, datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel


# === Profile ===

class ProfileSchema(BaseModel):
    goals: str = ""
    equipment: str = ""
    injuries: str = ""
    preferences: str = ""


# === Plan ===

class PlanCreate(BaseModel):
    name: str
    description: str = ""
    is_active: bool = True


class PlanUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class PlanResponse(BaseModel):
    id: int
    name: str
    description: str
    is_active: bool
    queued_session_id: Optional[int] = None
    created_at: Optional[str] = None


# === Exercise ===

class ExerciseSchema(BaseModel):
    text: str
    order_index: int = 0
    entry_type: str = "actual"
    id: Optional[int] = None


# === Workout Session ===

class SessionResponse(BaseModel):
    id: Optional[int] = None
    plan_id: Optional[int] = None
    plan_name: Optional[str] = None
    title: Optional[str] = None
    date: str
    status: str = "planned"
    notes: Optional[str] = None
    duration_minutes: Optional[int] = None
    user_context: Optional[str] = None
    llm_reasoning: Optional[str] = None
    created_at: Optional[str] = None
    completed_at: Optional[str] = None
    planned_exercises: List[ExerciseSchema] = []
    actual_exercises: List[ExerciseSchema] = []


# === Generate Workout ===

class GenerateRequest(BaseModel):
    plan_id: int
    user_context: str = ""


class GenerateResponse(BaseModel):
    title: str
    reasoning: str
    exercises: List[str]
    plan_id: int


class QueueRequest(BaseModel):
    plan_id: int
    title: str
    exercises: List[str]
    reasoning: str = ""
    user_context: str = ""


# === Log Workout ===

class ParseLogRequest(BaseModel):
    text: str
    planned_exercises: List[str] = []


class ParseLogResponse(BaseModel):
    exercises: List[str]
    notes: str


class CompleteSessionRequest(BaseModel):
    exercises: List[str]
    notes: str = ""
    duration_minutes: Optional[int] = None


class AdhocSessionRequest(BaseModel):
    exercises: List[str]
    title: str = "Workout"
    plan_id: Optional[int] = None
    notes: str = ""
    duration_minutes: Optional[int] = None
    date: Optional[str] = None


class FeedbackRequest(BaseModel):
    session_id: int


# === History ===

class HistoryQuery(BaseModel):
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    status: Optional[str] = None
    plan_id: Optional[int] = None
    limit: int = 50


# === Plans Chat ===

class PlanChatRequest(BaseModel):
    messages: List[Dict[str, str]]
    plan_id: Optional[int] = None  # If modifying existing plan


class PlanChatResponse(BaseModel):
    reply: str


class ExtractPlanRequest(BaseModel):
    messages: List[Dict[str, str]]


class ExtractPlanResponse(BaseModel):
    name: str
    description: str


class ExampleWorkoutsRequest(BaseModel):
    plan_name: str
    plan_description: str


class ExampleWorkoutsResponse(BaseModel):
    workouts: List[Dict[str, Any]]


# === Dev Tools ===

class ExportResponse(BaseModel):
    data: str


class ImportRequest(BaseModel):
    data: Dict[str, Any]
    conflict_resolutions: Dict[str, str] = {}


class ImportValidateRequest(BaseModel):
    data: Dict[str, Any]


class ConflictResponse(BaseModel):
    entity_type: str
    existing_name: str
    imported_name: str
    existing_data: Dict[str, Any]
    imported_data: Dict[str, Any]


class ImportValidateResponse(BaseModel):
    valid: bool
    errors: List[str]
    conflicts: List[ConflictResponse]
    summary: Dict[str, Any]


class ImportResultResponse(BaseModel):
    profiles_imported: int
    plans_imported: int
    plans_skipped: int
    sessions_imported: int
    sessions_skipped: int
    exercises_imported: int
    errors: List[str]


class SimulateRequest(BaseModel):
    plan_id: int
    num_workouts: int = 7
    start_date: Optional[str] = None


class SimulateWorkout(BaseModel):
    date: str
    title: str
    reasoning: str
    exercises: List[str]


class SimulateResponse(BaseModel):
    workouts: List[SimulateWorkout]


# === Import Workouts (History page) ===

class ParseImportRequest(BaseModel):
    text: str


class ParseImportResponse(BaseModel):
    workouts: List[Dict[str, Any]]


class ImportWorkoutsRequest(BaseModel):
    workouts: List[Dict[str, Any]]
    plan_id: int
