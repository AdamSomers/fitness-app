import json
import re
from typing import List, Tuple, Dict, Any
from models.domain import ExerciseEntry


def extract_json_block(text: str) -> dict:
    json_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if json_match:
        json_str = json_match.group(1).strip()
    else:
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end > start:
            json_str = text[start:end]
        else:
            raise ValueError("No JSON found in response")

    return json.loads(json_str)


def parse_workout_plan(response: str) -> Tuple[List[ExerciseEntry], str, str]:
    """Parse workout generation response. Returns (exercises, reasoning, title)."""
    reasoning_match = re.match(r"^(.*?)(?=```|{)", response, re.DOTALL)
    reasoning = reasoning_match.group(1).strip() if reasoning_match else ""

    data = extract_json_block(response)

    title = data.get("title", "Workout")
    exercises = []

    for ex_data in data.get("exercises", []):
        exercises.append(
            ExerciseEntry(
                name=ex_data.get("name", "Unknown"),
                sets=ex_data.get("sets"),
                reps=str(ex_data.get("reps", "")) if ex_data.get("reps") else None,
                weight=ex_data.get("weight"),
                unit=ex_data.get("unit", "lbs"),
                is_warmup=ex_data.get("is_warmup", False),
                notes=ex_data.get("notes"),
                entry_type="planned",
            )
        )

    return exercises, reasoning, title


def parse_workout_log(response: str) -> List[ExerciseEntry]:
    data = extract_json_block(response)
    exercises = []

    for ex_data in data.get("exercises", []):
        exercises.append(
            ExerciseEntry(
                name=ex_data.get("name", "Unknown"),
                sets=ex_data.get("sets"),
                reps=str(ex_data.get("reps", "")) if ex_data.get("reps") else None,
                weight=ex_data.get("weight"),
                unit=ex_data.get("unit", "lbs"),
                is_warmup=ex_data.get("is_warmup", False),
                notes=ex_data.get("notes"),
                entry_type="actual",
            )
        )

    return exercises


def parse_plan_data(response: str) -> Tuple[str, str]:
    """Parse plan extraction response. Returns (name, description)."""
    data = extract_json_block(response)
    return data.get("name", "Training Plan"), data.get("description", "")


def parse_example_workouts(response: str) -> List[Dict[str, Any]]:
    """Parse example workouts response. Returns list of workout dicts."""
    data = extract_json_block(response)
    workouts = []

    for w in data.get("workouts", []):
        exercises = []
        for ex_data in w.get("exercises", []):
            exercises.append({
                "name": ex_data.get("name", "Unknown"),
                "sets": ex_data.get("sets"),
                "reps": str(ex_data.get("reps", "")) if ex_data.get("reps") else None,
                "weight": ex_data.get("weight"),
                "unit": ex_data.get("unit", "lbs"),
            })

        workouts.append({
            "title": w.get("title", "Workout"),
            "description": w.get("description", ""),
            "exercises": exercises,
        })

    return workouts
