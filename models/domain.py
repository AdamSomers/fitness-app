from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Literal, Optional, List


@dataclass
class ExerciseEntry:
    text: str  # Full exercise description (e.g., "Squat: 3x5 @ 155 lbs")
    order_index: int = 0
    entry_type: Literal["planned", "actual"] = "actual"
    id: Optional[int] = None


@dataclass
class Plan:
    name: str
    description: str = ""
    is_active: bool = True
    id: Optional[int] = None
    queued_session_id: Optional[int] = None
    created_at: Optional[datetime] = None


@dataclass
class WorkoutSession:
    date: date
    plan_id: Optional[int] = None
    title: Optional[str] = None
    status: Literal["planned", "completed", "skipped"] = "planned"
    notes: Optional[str] = None
    duration_minutes: Optional[int] = None
    user_context: Optional[str] = None
    llm_reasoning: Optional[str] = None
    planned_exercises: List[ExerciseEntry] = field(default_factory=list)
    actual_exercises: List[ExerciseEntry] = field(default_factory=list)
    id: Optional[int] = None
    created_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    # Populated when joining with plans table
    plan_name: Optional[str] = None


@dataclass
class UserProfile:
    goals: str = ""
    equipment: str = ""
    injuries: str = ""
    preferences: str = ""
