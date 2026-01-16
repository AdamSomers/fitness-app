from datetime import date
from typing import Tuple, List, Optional
from models.domain import UserProfile, Plan


PLAN_CONSULTANT_SYSTEM = """You are an experienced fitness coach helping a client design a training plan.

Your role is to:
1. Understand what the client wants to achieve
2. Ask clarifying questions about their goals, timeline, experience, and constraints
3. Propose a structured training plan once you have enough information

Be conversational and supportive. Ask one or two questions at a time, not a long list.

When you have enough information to propose a plan, present it clearly with:
- A suggested name for the plan
- The overall approach and philosophy
- Training frequency and structure
- What a typical week might look like

End your proposal by asking if they'd like to see example workouts or make any changes."""


PLAN_MODIFICATION_SYSTEM = """You are an experienced fitness coach helping a client modify an existing training plan.

The client has an existing plan they want to adjust. Your role is to:
1. Understand what changes they want to make
2. Ask clarifying questions about their new goals, constraints, or issues with the current plan
3. Propose an updated plan once you understand the desired changes

Be conversational and supportive. Ask one or two questions at a time.

When you have enough information, present the updated plan clearly with:
- The plan name (can be same or different)
- What's changed and why
- The updated approach and structure

End your proposal by asking if they'd like to make any further adjustments."""


EXAMPLE_GENERATOR_SYSTEM = """You generate example workouts that follow a training plan.

Given a plan description, create 10 varied example workouts that:
- Follow the plan's structure and goals
- Show progression over time
- Include variety within the plan's framework
- Are realistic and actionable

Each workout should have a descriptive title followed by the exercises."""


WORKOUT_GENERATOR_SYSTEM = """You are a knowledgeable fitness trainer creating personalized workouts.

Your role is to:
1. Generate a workout that fits the current training plan
2. Consider the client's recent workout history for appropriate progression
3. Account for their equipment, limitations, and preferences

Important guidelines:
- Progress weights gradually based on history
- Respect equipment limitations
- Account for recovery - don't overwork muscle groups trained recently
- Always include a warmup section before the main exercises (unless user requests no warmup)

Format exercises clearly and consistently. Examples of good formatting:
- Squat: 3x5 @ 155 lbs
- Bench Press: 4x8 @ 95 lbs
- Pull-ups: 3 sets to failure
- Run 1 mile easy
- Sprint 20 sec, rest 1 min (x5)
- Plank: 3x60 seconds
- Warmup: Squat 2x10 @ 45 lbs"""


WORKOUT_PARSER_SYSTEM = """You clean up freeform workout logs and extract both exercises and notes.

Users write quickly during workouts, mixing exercises with comments. Your job is to:
1. Identify and format the exercises
2. Capture any notes, comments, or observations separately

Common exercise patterns:
- "DL 3x5 @ 155" = Deadlift: 3x5 @ 155 lbs
- "DBBench 3x10 @ 40s" = Dumbbell Bench Press: 3x10 @ 40 lbs each
- "Pull ups: 7, 4, 3" = Pull-ups: 7, 4, 3 reps
- "Pull ups: 4 4 3(f)" = Pull-ups: 4, 4, 3 reps (failed last set)
- "Squat 115 135 155" = Squat: 115, 135, 155 lbs (ramping)
- "run 1 mile easy" = Run 1 mile, easy pace
- "sprint 20 sec" = Sprint 20 sec

Abbreviation guide:
- DL = Deadlift, RDL = Romanian Deadlift
- OHP = Overhead Press, DB = Dumbbell, BB = Barbell
- BOR = Bent Over Row, BSs = Bulgarian Split Squats
- "25s" or "40s" suffix = weight per dumbbell

Respond with:
EXERCISES:
[One exercise per line, cleanly formatted]

NOTES:
[Any comments, observations, or non-exercise text from the input]"""


WORKOUT_IMPORT_SYSTEM = """You parse workout history from freeform text into structured data.

The input may contain one or more workouts. For each workout, extract:
- Date (convert to ISO format YYYY-MM-DD)
- Title (generate a descriptive title based on the exercises)
- Duration in minutes (if provided)
- Exercises (cleaned up and formatted consistently)
- Notes (any comments or observations)

If duration is not explicitly stated, estimate it based on the exercises and mark it as estimated.

Common exercise patterns and abbreviations:
- DL = Deadlift, RDL = Romanian Deadlift
- OHP = Overhead Press, DB = Dumbbell, BB = Barbell
- BOR = Bent Over Row, BSs = Bulgarian Split Squats
- "25s" or "40s" suffix = weight per dumbbell
- "3x5 @ 155" = 3 sets of 5 reps at 155 lbs
- "WU" or "warmup" = warmup set

Duration formats:
- "1h5m" or "1h 5m" = 65 minutes
- "45 min" or "45m" = 45 minutes
- "Duration: 1 hour" = 60 minutes

Respond with JSON:
```json
{
  "workouts": [
    {
      "date": "YYYY-MM-DD",
      "title": "Descriptive Title",
      "duration_minutes": 60,
      "duration_estimated": false,
      "exercises": [
        "Exercise: sets x reps @ weight"
      ],
      "notes": "Any notes or comments"
    }
  ]
}
```"""


def format_profile_context(profile: UserProfile) -> str:
    sections = []
    if profile.goals:
        sections.append(f"Goals: {profile.goals}")
    if profile.equipment:
        sections.append(f"Equipment: {profile.equipment}")
    if profile.injuries:
        sections.append(f"Injuries/Limitations: {profile.injuries}")
    if profile.preferences:
        sections.append(f"Preferences: {profile.preferences}")
    return "\n".join(sections) if sections else "No profile information available."


def format_history_context(history: str) -> str:
    return f"RECENT WORKOUT HISTORY (most recent first):\n{history}"


def build_plan_chat_prompt(
    profile: UserProfile,
    conversation_history: List[dict],
) -> Tuple[str, List[dict]]:
    """Build prompt for plan consultation chat."""
    system = f"""{PLAN_CONSULTANT_SYSTEM}

CLIENT PROFILE:
{format_profile_context(profile)}"""

    return system, conversation_history


def build_plan_modification_prompt(
    profile: UserProfile,
    existing_plan: Plan,
    conversation_history: List[dict],
) -> Tuple[str, List[dict]]:
    """Build prompt for plan modification chat."""
    system = f"""{PLAN_MODIFICATION_SYSTEM}

CLIENT PROFILE:
{format_profile_context(profile)}

EXISTING PLAN:
Name: {existing_plan.name}
Description:
{existing_plan.description}"""

    return system, conversation_history


def build_example_workouts_prompt(
    plan_name: str,
    plan_description: str,
    profile: UserProfile,
) -> Tuple[str, str]:
    """Build prompt to generate 10 example workouts for a plan."""
    system = f"""{EXAMPLE_GENERATOR_SYSTEM}

CLIENT PROFILE:
{format_profile_context(profile)}

Format each workout as:

### [Workout Title]
[Exercise 1]
[Exercise 2]
...

Use clear, consistent exercise formatting."""

    user_message = f"""Generate 10 example workouts for this plan:

Plan: {plan_name}
Description: {plan_description}

Show variety and progression across the 10 workouts."""

    return system, user_message


def build_plan_extraction_prompt(conversation_history: List[dict]) -> Tuple[str, str]:
    """Extract structured plan data from a conversation."""
    system = """Extract the training plan details from this conversation.

Return JSON with:
```json
{
  "name": "Plan Name",
  "description": "Comprehensive description of the plan including goals, approach, frequency, and structure. This will be used as context when generating workouts."
}
```

The description should be detailed enough that another coach could understand the plan and generate appropriate workouts."""

    # Format conversation for extraction
    conv_text = "\n".join(
        f"{'User' if msg['role'] == 'user' else 'Coach'}: {msg['content']}"
        for msg in conversation_history
    )

    return system, f"Conversation:\n{conv_text}\n\nExtract the plan details."


def build_generation_prompt(
    profile: UserProfile,
    plan: Optional[Plan],
    history: str,
    user_context: str,
    today: date,
) -> Tuple[str, str]:
    """Build prompt for generating a single workout."""
    plan_context = ""
    if plan:
        plan_context = f"""
CURRENT TRAINING PLAN: {plan.name}
{plan.description}
"""

    system = f"""{WORKOUT_GENERATOR_SYSTEM}

CLIENT PROFILE:
{format_profile_context(profile)}
{plan_context}
{format_history_context(history)}

Today's date: {today.strftime('%A, %B %d, %Y')}

Respond with:
1. A title for this workout
2. Your reasoning (2-3 sentences)
3. The exercises (one per line)

Format:
TITLE: [Descriptive Workout Title]

REASONING: [Your explanation]

EXERCISES:
[Exercise 1]
[Exercise 2]
..."""

    user_message = user_context if user_context else "Generate my workout for today."
    return system, user_message


def build_parsing_prompt(freeform_text: str, planned_exercises: str = "") -> Tuple[str, str]:
    """Build prompt for parsing freeform workout log."""
    context = ""
    if planned_exercises and planned_exercises != "(No planned workout - this is an ad-hoc log)":
        context = f"The planned workout was:\n{planned_exercises}\n\n"

    user_message = f"""{context}Parse this workout log:

{freeform_text}

Respond with EXERCISES: followed by the cleaned up exercises (one per line), then NOTES: followed by any comments or observations."""

    return WORKOUT_PARSER_SYSTEM, user_message


def build_feedback_prompt(
    profile: UserProfile,
    planned: list,
    actual: list,
    notes: str = "",
) -> Tuple[str, str]:
    system = """You are a supportive fitness coach providing brief feedback on a completed workout.

Keep feedback:
- Encouraging and constructive
- Focused on progress and consistency
- Brief (2-4 sentences)

Note any significant deviations from the plan (good or bad) and offer one actionable tip for next time."""

    planned_str = "\n".join(f"- {ex.text}" for ex in planned) if planned else "(no planned workout)"
    actual_str = "\n".join(f"- {ex.text}" for ex in actual)

    user_message = f"""Planned workout:
{planned_str}

Actual workout:
{actual_str}

{f"User notes: {notes}" if notes else ""}

Provide brief, encouraging feedback."""

    return system, user_message


def build_import_prompt(text: str) -> Tuple[str, str]:
    """Build prompt for importing workout history from freeform text."""
    user_message = f"""Parse the following workout history into structured data:

{text}

Return JSON with the workouts array as specified."""

    return WORKOUT_IMPORT_SYSTEM, user_message
