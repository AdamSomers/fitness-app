import json
import re
from typing import List, Tuple, Dict, Any
from models.domain import ExerciseEntry


def extract_json_block(text: str) -> dict:
    """Extract JSON from response (still used for plan extraction)."""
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
    lines = response.strip().split('\n')

    title = "Workout"
    reasoning = ""
    exercises = []
    in_exercises = False
    in_reasoning = False

    for line in lines:
        line_stripped = line.strip()

        if line_stripped.upper().startswith("TITLE:"):
            title = line_stripped[6:].strip()
            in_reasoning = False
            in_exercises = False
        elif line_stripped.upper().startswith("REASONING:"):
            reasoning = line_stripped[10:].strip()
            in_reasoning = True
            in_exercises = False
        elif line_stripped.upper().startswith("EXERCISES:"):
            in_exercises = True
            in_reasoning = False
        elif in_exercises and line_stripped:
            # Remove leading bullet/dash if present
            exercise_text = re.sub(r'^[-•*]\s*', '', line_stripped)
            if exercise_text:
                exercises.append(ExerciseEntry(text=exercise_text, entry_type="planned"))
        elif in_reasoning and line_stripped:
            # Continue reasoning on next line
            reasoning += " " + line_stripped

    return exercises, reasoning.strip(), title


def parse_workout_log(response: str) -> Tuple[List[ExerciseEntry], str]:
    """Parse workout log response. Returns (exercises, notes)."""
    lines = response.strip().split('\n')

    exercises = []
    notes_lines = []
    in_exercises = False
    in_notes = False

    for line in lines:
        line_stripped = line.strip()

        if line_stripped.upper().startswith("EXERCISES:"):
            in_exercises = True
            in_notes = False
        elif line_stripped.upper().startswith("NOTES:"):
            in_notes = True
            in_exercises = False
            # Check if notes content is on the same line
            notes_content = line_stripped[6:].strip()
            if notes_content:
                notes_lines.append(notes_content)
        elif in_exercises and line_stripped:
            # Remove leading bullet/dash if present
            exercise_text = re.sub(r'^[-•*]\s*', '', line_stripped)
            if exercise_text:
                exercises.append(ExerciseEntry(text=exercise_text, entry_type="actual"))
        elif in_notes and line_stripped:
            notes_lines.append(line_stripped)

    notes = " ".join(notes_lines).strip()
    return exercises, notes


def parse_plan_data(response: str) -> Tuple[str, str]:
    """Parse plan extraction response. Returns (name, description)."""
    data = extract_json_block(response)
    return data.get("name", "Training Plan"), data.get("description", "")


def parse_example_workouts(response: str) -> List[Dict[str, Any]]:
    """Parse example workouts response. Returns list of workout dicts with title and exercises."""
    workouts = []
    current_workout = None

    for line in response.strip().split('\n'):
        line = line.strip()

        # New workout starts with ### Title
        if line.startswith('###'):
            if current_workout:
                workouts.append(current_workout)
            title = line.lstrip('#').strip()
            current_workout = {"title": title, "exercises": []}
        elif current_workout is not None and line:
            # Remove leading bullet/dash if present
            exercise_text = re.sub(r'^[-•*]\s*', '', line)
            if exercise_text and not exercise_text.startswith('#'):
                current_workout["exercises"].append(exercise_text)

    # Add last workout
    if current_workout:
        workouts.append(current_workout)

    return workouts


def parse_workout_import(response: str) -> List[Dict[str, Any]]:
    """Parse workout import response. Returns list of workout dicts.

    Each workout dict contains:
    - date: str (ISO format)
    - title: str
    - duration_minutes: int or None
    - duration_estimated: bool
    - exercises: List[str]
    - notes: str
    """
    data = extract_json_block(response)
    workouts_data = data.get("workouts", [])

    result = []
    for workout in workouts_data:
        result.append({
            "date": workout.get("date", ""),
            "title": workout.get("title", "Workout"),
            "duration_minutes": workout.get("duration_minutes"),
            "duration_estimated": workout.get("duration_estimated", False),
            "exercises": workout.get("exercises", []),
            "notes": workout.get("notes", ""),
        })

    return result
