"""Tests for LLM response parsers."""
import pytest
from llm.parsers import (
    extract_json_block,
    parse_workout_plan,
    parse_workout_log,
    parse_plan_data,
    parse_example_workouts,
    parse_workout_import,
)
from tests.fixtures.sample_llm_responses import (
    WORKOUT_GENERATION_RESPONSE,
    WORKOUT_GENERATION_NO_TITLE,
    WORKOUT_GENERATION_BULLET_VARIATIONS,
    WORKOUT_LOG_RESPONSE,
    WORKOUT_LOG_EMPTY_NOTES,
    WORKOUT_LOG_SAME_LINE_NOTES,
    WORKOUT_LOG_MULTILINE_NOTES,
    PLAN_EXTRACTION_RESPONSE,
    PLAN_EXTRACTION_NO_BLOCK,
    PLAN_EXTRACTION_MISSING_FIELDS,
    EXAMPLE_WORKOUTS_RESPONSE,
    WORKOUT_IMPORT_SINGLE,
    WORKOUT_IMPORT_MULTIPLE,
    WORKOUT_IMPORT_MINIMAL,
)


class TestExtractJsonBlock:
    """Tests for JSON extraction from LLM responses."""

    def test_extracts_json_from_code_block(self):
        text = '''Here's the plan:
```json
{"name": "Strength Program", "description": "A 3-day program"}
```'''
        result = extract_json_block(text)
        assert result["name"] == "Strength Program"
        assert result["description"] == "A 3-day program"

    def test_extracts_json_from_code_block_without_annotation(self):
        text = '''```
{"name": "Program", "description": "Test"}
```'''
        result = extract_json_block(text)
        assert result["name"] == "Program"

    def test_extracts_json_without_code_block(self):
        text = 'The plan is {"name": "Test", "description": "Desc"} as requested.'
        result = extract_json_block(text)
        assert result["name"] == "Test"
        assert result["description"] == "Desc"

    def test_raises_on_no_json(self):
        with pytest.raises(ValueError, match="No JSON found"):
            extract_json_block("No JSON here at all")

    def test_raises_on_invalid_json(self):
        with pytest.raises(Exception):  # json.JSONDecodeError
            extract_json_block('{"invalid": json without quotes}')

    def test_handles_nested_json(self):
        text = '{"outer": {"inner": "value"}, "list": [1, 2, 3]}'
        result = extract_json_block(text)
        assert result["outer"]["inner"] == "value"
        assert result["list"] == [1, 2, 3]


class TestParseWorkoutPlan:
    """Tests for workout plan parsing."""

    def test_parses_complete_response(self):
        exercises, reasoning, title = parse_workout_plan(WORKOUT_GENERATION_RESPONSE)

        assert title == "Lower Body Strength Day"
        assert "upper body" in reasoning.lower()
        assert "squat" in reasoning.lower()
        assert len(exercises) == 5
        assert exercises[0].text == "Warmup: Squat 2x10 @ 45 lbs"
        assert exercises[0].entry_type == "planned"

    def test_handles_missing_title(self):
        exercises, reasoning, title = parse_workout_plan(WORKOUT_GENERATION_NO_TITLE)

        assert title == "Workout"  # Default
        assert len(exercises) == 2
        assert "recovery" in reasoning.lower()

    def test_handles_bullet_variations(self):
        exercises, _, _ = parse_workout_plan(WORKOUT_GENERATION_BULLET_VARIATIONS)

        assert len(exercises) == 3
        assert exercises[0].text == "Exercise with asterisk"
        assert exercises[1].text == "Exercise with dash"
        assert exercises[2].text == "Exercise with bullet"

    def test_handles_multiline_reasoning(self):
        response = """TITLE: Test

REASONING: First line of reasoning.
Continued reasoning on next line.
And more here.

EXERCISES:
- Test exercise"""

        exercises, reasoning, title = parse_workout_plan(response)

        assert "First line" in reasoning
        assert "Continued reasoning" in reasoning
        assert "more here" in reasoning
        assert len(exercises) == 1

    def test_sets_entry_type_to_planned(self):
        exercises, _, _ = parse_workout_plan(WORKOUT_GENERATION_RESPONSE)

        for exercise in exercises:
            assert exercise.entry_type == "planned"

    def test_handles_empty_response(self):
        exercises, reasoning, title = parse_workout_plan("")

        assert title == "Workout"
        assert reasoning == ""
        assert len(exercises) == 0


class TestParseWorkoutLog:
    """Tests for workout log parsing."""

    def test_parses_exercises_and_notes(self):
        exercises, notes = parse_workout_log(WORKOUT_LOG_RESPONSE)

        assert len(exercises) == 3
        assert exercises[0].text == "Deadlift: 3x5 @ 155 lbs"
        assert exercises[0].entry_type == "actual"
        assert "Grip was fatiguing" in notes
        assert "chalk" in notes

    def test_handles_empty_notes(self):
        exercises, notes = parse_workout_log(WORKOUT_LOG_EMPTY_NOTES)

        assert len(exercises) == 2
        assert notes == ""

    def test_handles_notes_on_same_line(self):
        exercises, notes = parse_workout_log(WORKOUT_LOG_SAME_LINE_NOTES)

        assert len(exercises) == 1
        assert notes == "Quick note here"

    def test_handles_multiline_notes(self):
        exercises, notes = parse_workout_log(WORKOUT_LOG_MULTILINE_NOTES)

        assert "First note" in notes
        assert "Second note" in notes
        assert "Third note" in notes

    def test_sets_entry_type_to_actual(self):
        exercises, _ = parse_workout_log(WORKOUT_LOG_RESPONSE)

        for exercise in exercises:
            assert exercise.entry_type == "actual"

    def test_handles_empty_response(self):
        exercises, notes = parse_workout_log("")

        assert len(exercises) == 0
        assert notes == ""


class TestParsePlanData:
    """Tests for plan data extraction."""

    def test_parses_json_plan_from_code_block(self):
        name, description = parse_plan_data(PLAN_EXTRACTION_RESPONSE)

        assert name == "5x5 Linear Progression"
        assert "beginner-friendly" in description
        assert "compound movements" in description

    def test_parses_json_without_code_block(self):
        name, description = parse_plan_data(PLAN_EXTRACTION_NO_BLOCK)

        assert name == "Simple Plan"
        assert description == "Basic workout routine"

    def test_provides_defaults_for_missing_fields(self):
        name, description = parse_plan_data(PLAN_EXTRACTION_MISSING_FIELDS)

        assert name == "Training Plan"
        assert description == ""


class TestParseExampleWorkouts:
    """Tests for example workout parsing."""

    def test_parses_multiple_workouts(self):
        workouts = parse_example_workouts(EXAMPLE_WORKOUTS_RESPONSE)

        assert len(workouts) == 3
        assert workouts[0]["title"] == "Day 1 - Upper Body"
        assert len(workouts[0]["exercises"]) == 3
        assert workouts[1]["title"] == "Day 2 - Lower Body"
        assert workouts[2]["title"] == "Day 3 - Full Body"

    def test_parses_exercises_correctly(self):
        workouts = parse_example_workouts(EXAMPLE_WORKOUTS_RESPONSE)

        assert "Bench Press: 3x5 @ 95 lbs" in workouts[0]["exercises"]
        assert "Squat: 3x5 @ 135 lbs" in workouts[1]["exercises"]

    def test_handles_empty_response(self):
        workouts = parse_example_workouts("")
        assert workouts == []

    def test_strips_hash_from_title(self):
        response = """### My Workout Title
- Exercise 1
- Exercise 2"""

        workouts = parse_example_workouts(response)

        assert workouts[0]["title"] == "My Workout Title"
        assert "###" not in workouts[0]["title"]

    def test_handles_single_workout(self):
        response = """### Only Workout
- Single Exercise"""

        workouts = parse_example_workouts(response)

        assert len(workouts) == 1
        assert workouts[0]["title"] == "Only Workout"
        assert len(workouts[0]["exercises"]) == 1


class TestParseWorkoutImport:
    """Tests for workout import parsing."""

    def test_parses_single_workout(self):
        workouts = parse_workout_import(WORKOUT_IMPORT_SINGLE)

        assert len(workouts) == 1
        assert workouts[0]["date"] == "2025-01-15"
        assert workouts[0]["title"] == "Strength Training"
        assert workouts[0]["duration_minutes"] == 65
        assert workouts[0]["duration_estimated"] is False
        assert len(workouts[0]["exercises"]) == 8
        assert "Deadlift" in workouts[0]["exercises"][0]

    def test_parses_multiple_workouts(self):
        workouts = parse_workout_import(WORKOUT_IMPORT_MULTIPLE)

        assert len(workouts) == 2
        assert workouts[0]["date"] == "2025-01-15"
        assert workouts[0]["title"] == "Upper Body Push"
        assert workouts[1]["date"] == "2025-01-13"
        assert workouts[1]["title"] == "Lower Body"

    def test_handles_estimated_duration(self):
        workouts = parse_workout_import(WORKOUT_IMPORT_MULTIPLE)

        assert workouts[0]["duration_estimated"] is True
        assert workouts[1]["duration_estimated"] is False

    def test_parses_notes(self):
        workouts = parse_workout_import(WORKOUT_IMPORT_MULTIPLE)

        assert workouts[0]["notes"] == "Felt strong today"
        assert workouts[1]["notes"] == ""

    def test_provides_defaults_for_missing_fields(self):
        workouts = parse_workout_import(WORKOUT_IMPORT_MINIMAL)

        assert len(workouts) == 1
        assert workouts[0]["date"] == "2025-01-10"
        assert workouts[0]["title"] == "Workout"  # Default
        assert workouts[0]["duration_minutes"] is None  # Default
        assert workouts[0]["duration_estimated"] is False  # Default
        assert workouts[0]["notes"] == ""  # Default
        assert len(workouts[0]["exercises"]) == 1
