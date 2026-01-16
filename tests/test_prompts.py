"""Tests for LLM prompt builders."""
import pytest
from datetime import date
from llm.prompts import (
    format_profile_context,
    format_history_context,
    build_generation_prompt,
    build_parsing_prompt,
    build_feedback_prompt,
    build_plan_chat_prompt,
    build_plan_modification_prompt,
    build_example_workouts_prompt,
    build_plan_extraction_prompt,
    build_import_prompt,
)
from models.domain import ExerciseEntry, Plan


class TestFormatProfileContext:
    """Tests for profile context formatting."""

    def test_formats_complete_profile(self, sample_profile):
        result = format_profile_context(sample_profile)

        assert "Goals:" in result
        assert "Build strength" in result
        assert "Equipment:" in result
        assert "Barbell" in result
        assert "Injuries/Limitations:" in result
        assert "lower back" in result
        assert "Preferences:" in result
        assert "Morning workouts" in result

    def test_handles_empty_profile(self, empty_profile):
        result = format_profile_context(empty_profile)

        assert result == "No profile information available."

    def test_handles_partial_profile(self, partial_profile):
        result = format_profile_context(partial_profile)

        assert "Goals: Get fit" in result
        # Empty equipment should not appear
        assert "Equipment:" not in result


class TestFormatHistoryContext:
    """Tests for history context formatting."""

    def test_formats_history_with_header(self):
        history = "## 2024-01-15 - Workout\n- Squat: 3x5"
        result = format_history_context(history)

        assert "RECENT WORKOUT HISTORY" in result
        assert "most recent first" in result.lower()
        assert history in result

    def test_handles_empty_history(self):
        result = format_history_context("")

        assert "RECENT WORKOUT HISTORY" in result


class TestBuildGenerationPrompt:
    """Tests for workout generation prompt building."""

    def test_builds_complete_prompt(self, sample_profile, sample_plan):
        system, user_msg = build_generation_prompt(
            profile=sample_profile,
            plan=sample_plan,
            history="No previous workouts",
            user_context="Focus on legs today",
            today=date(2024, 1, 15),
        )

        # System prompt checks
        assert "fitness trainer" in system.lower()
        assert "Build strength" in system
        assert sample_plan.name in system
        assert "January 15, 2024" in system
        assert "EXERCISES:" in system  # Format instructions

        # User message checks
        assert user_msg == "Focus on legs today"

    def test_uses_default_user_message(self, sample_profile):
        system, user_msg = build_generation_prompt(
            profile=sample_profile,
            plan=None,
            history="",
            user_context="",
            today=date(2024, 1, 15),
        )

        assert "Generate my workout" in user_msg

    def test_handles_no_plan(self, sample_profile):
        system, _ = build_generation_prompt(
            profile=sample_profile,
            plan=None,
            history="",
            user_context="",
            today=date(2024, 1, 15),
        )

        assert "CURRENT TRAINING PLAN" not in system

    def test_includes_plan_when_provided(self, sample_profile, sample_plan):
        system, _ = build_generation_prompt(
            profile=sample_profile,
            plan=sample_plan,
            history="",
            user_context="",
            today=date(2024, 1, 15),
        )

        assert "CURRENT TRAINING PLAN" in system
        assert sample_plan.name in system
        assert "compound lifts" in system

    def test_includes_history(self, sample_profile):
        history = "## Jan 14 - Workout\n- Bench: 3x5 @ 135"
        system, _ = build_generation_prompt(
            profile=sample_profile,
            plan=None,
            history=history,
            user_context="",
            today=date(2024, 1, 15),
        )

        assert "Bench: 3x5 @ 135" in system


class TestBuildParsingPrompt:
    """Tests for workout log parsing prompt building."""

    def test_includes_planned_exercises(self):
        system, user_msg = build_parsing_prompt(
            freeform_text="DL 3x5 @ 155",
            planned_exercises="- Deadlift: 3x5 @ 155 lbs\n- Squat: 3x5 @ 135 lbs"
        )

        assert "DL 3x5 @ 155" in user_msg
        assert "planned workout was" in user_msg.lower()
        assert "Deadlift" in user_msg

    def test_handles_no_planned_exercises(self):
        system, user_msg = build_parsing_prompt(
            freeform_text="Squat 135 3x5",
            planned_exercises=""
        )

        assert "Squat 135 3x5" in user_msg
        assert "planned workout was" not in user_msg.lower()

    def test_handles_adhoc_marker(self):
        system, user_msg = build_parsing_prompt(
            freeform_text="Random workout today",
            planned_exercises="(No planned workout - this is an ad-hoc log)"
        )

        assert "planned workout was" not in user_msg.lower()
        assert "Random workout today" in user_msg

    def test_system_prompt_contains_abbreviations(self):
        system, _ = build_parsing_prompt(freeform_text="test", planned_exercises="")

        assert "DL = Deadlift" in system
        assert "OHP = Overhead Press" in system


class TestBuildFeedbackPrompt:
    """Tests for feedback prompt building."""

    def test_builds_feedback_prompt_with_comparison(self, sample_profile):
        planned = [
            ExerciseEntry(text="Squat: 3x5 @ 155 lbs", entry_type="planned"),
            ExerciseEntry(text="Bench: 3x5 @ 135 lbs", entry_type="planned"),
        ]
        actual = [
            ExerciseEntry(text="Squat: 3x5 @ 145 lbs", entry_type="actual"),
            ExerciseEntry(text="Bench: 3x5 @ 135 lbs", entry_type="actual"),
        ]

        system, user_msg = build_feedback_prompt(
            profile=sample_profile,
            planned=planned,
            actual=actual,
            notes="Had to drop squat weight - back was tight"
        )

        assert "fitness coach" in system.lower()
        assert "Planned workout" in user_msg
        assert "Actual workout" in user_msg
        assert "155 lbs" in user_msg
        assert "145 lbs" in user_msg
        assert "back was tight" in user_msg

    def test_handles_empty_planned(self, sample_profile):
        actual = [ExerciseEntry(text="Squat: 3x5", entry_type="actual")]

        system, user_msg = build_feedback_prompt(
            profile=sample_profile,
            planned=[],
            actual=actual,
            notes=""
        )

        assert "no planned workout" in user_msg.lower()

    def test_handles_no_notes(self, sample_profile):
        planned = [ExerciseEntry(text="Test: 3x5", entry_type="planned")]
        actual = [ExerciseEntry(text="Test: 3x5", entry_type="actual")]

        system, user_msg = build_feedback_prompt(
            profile=sample_profile,
            planned=planned,
            actual=actual,
            notes=""
        )

        assert "User notes:" not in user_msg


class TestBuildPlanChatPrompt:
    """Tests for plan consultation chat prompt."""

    def test_includes_profile_in_system(self, sample_profile):
        conversation = [{"role": "user", "content": "Help me build a plan"}]

        system, messages = build_plan_chat_prompt(
            profile=sample_profile,
            conversation_history=conversation
        )

        assert "fitness coach" in system.lower()
        assert "Build strength" in system
        assert messages == conversation

    def test_returns_conversation_unchanged(self, sample_profile):
        conversation = [
            {"role": "user", "content": "I want to get stronger"},
            {"role": "assistant", "content": "Great goal!"},
        ]

        _, messages = build_plan_chat_prompt(
            profile=sample_profile,
            conversation_history=conversation
        )

        assert messages == conversation


class TestBuildPlanModificationPrompt:
    """Tests for plan modification prompt."""

    def test_includes_existing_plan(self, sample_profile, sample_plan):
        conversation = [{"role": "user", "content": "Make it 4 days"}]

        system, messages = build_plan_modification_prompt(
            profile=sample_profile,
            existing_plan=sample_plan,
            conversation_history=conversation
        )

        assert "modify" in system.lower()
        assert sample_plan.name in system
        assert sample_plan.description in system


class TestBuildExampleWorkoutsPrompt:
    """Tests for example workouts generation prompt."""

    def test_builds_example_prompt(self, sample_profile):
        system, user_msg = build_example_workouts_prompt(
            plan_name="5x5 Program",
            plan_description="Strength training with compound lifts",
            profile=sample_profile
        )

        assert "10" in system  # Generate 10 workouts
        assert "example" in system.lower()
        assert "5x5 Program" in user_msg
        assert "compound lifts" in user_msg


class TestBuildPlanExtractionPrompt:
    """Tests for plan extraction from conversation."""

    def test_formats_conversation(self):
        conversation = [
            {"role": "user", "content": "I want a strength program"},
            {"role": "assistant", "content": "Here's a 5x5 plan..."},
        ]

        system, user_msg = build_plan_extraction_prompt(conversation)

        assert "JSON" in system
        assert "name" in system
        assert "description" in system
        assert "User: I want a strength" in user_msg
        assert "Coach: Here's a 5x5" in user_msg


class TestBuildImportPrompt:
    """Tests for workout import prompt building."""

    def test_builds_import_prompt(self):
        text = "Thursday Jan 15 2025\nSquat 3x5 @ 155"
        system, user_msg = build_import_prompt(text)

        assert "JSON" in system
        assert "Thursday Jan 15 2025" in user_msg
        assert "Squat 3x5 @ 155" in user_msg

    def test_system_contains_abbreviation_guide(self):
        system, _ = build_import_prompt("DL 3x5")

        assert "DL" in system
        assert "Deadlift" in system

    def test_system_requests_structured_output(self):
        system, _ = build_import_prompt("test")

        assert "workouts" in system  # JSON array key
        assert "date" in system
        assert "exercises" in system
        assert "duration_estimated" in system

    def test_handles_multiline_input(self):
        text = """Monday Jan 13
Bench 3x5 @ 135

Wednesday Jan 15
Squat 3x5 @ 155"""
        system, user_msg = build_import_prompt(text)

        assert "Monday Jan 13" in user_msg
        assert "Wednesday Jan 15" in user_msg
        assert "Bench" in user_msg
        assert "Squat" in user_msg
