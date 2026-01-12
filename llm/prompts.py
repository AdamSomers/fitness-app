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


EXAMPLE_GENERATOR_SYSTEM = """You generate example workouts that follow a training plan.

Given a plan description, create 10 varied example workouts that:
- Follow the plan's structure and goals
- Show progression over time
- Include variety within the plan's framework
- Are realistic and actionable

Each workout should have a descriptive title and list of exercises."""


WORKOUT_GENERATOR_SYSTEM = """You are a knowledgeable fitness trainer creating personalized workouts.

Your role is to:
1. Generate a workout that fits the current training plan
2. Consider the client's recent workout history for appropriate progression
3. Account for their equipment, limitations, and preferences

Always respond with:
1. A suggested title for this workout (e.g., "Upper Body Push", "Easy Recovery Run", "Full Body Strength")
2. A brief explanation of your reasoning (2-3 sentences)
3. The workout in the exact JSON format specified

Important guidelines:
- Progress weights gradually based on history
- Respect equipment limitations
- Account for recovery - don't overwork muscle groups trained recently
- Include warmup sets when appropriate"""


WORKOUT_PARSER_SYSTEM = """You parse freeform workout logs into structured exercise data.
Users write quickly during workouts, so be flexible with notation.

Common patterns to recognize:
- "DL 3x5 @ 155" = Deadlift, 3 sets of 5 reps at 155 lbs
- "DBBench 3x10 @ 40s" = Dumbbell Bench Press, 3 sets of 10 at 40 lbs (per dumbbell)
- "Pull ups: 7, 4, 3" or "Pull ups: 7 4 3" = Pull ups, 3 sets with 7, 4, 3 reps respectively
- "Pull ups: 4 4 3(f)" = Pull ups, 3 sets with 4, 4, 3 reps, failed on last set (note the failure)
- "Squat 115 135 155 155" = Squat, 4 sets ramping up in weight (assume 5 reps if not specified)
- "Bench 10 @ 95, 3x5 @ 120" = Bench press warmup (10 reps @ 95) then working sets (3x5 @ 120)
- "3x8 curls 25lb" = Bicep curls, 3 sets of 8 at 25 lbs
- "25s" or "40s" suffix = weight per dumbbell (e.g., 25s means 25 lb dumbbells)

Abbreviation guide:
- DL = Deadlift
- RDL = Romanian Deadlift
- BSs = Bulgarian Split Squats
- OHP = Overhead Press
- DB = Dumbbell
- BB = Barbell
- BOR = Bent Over Row

Important parsing rules:
- Space-separated numbers for reps (like "4 4 3") = different reps per set, record as "4,4,3"
- Failure indicators like "(f)", "(fail)", or "f" = add "failed" to notes field
- When sets have different reps, record the reps as a comma-separated string
- When weights ramp up, each weight typically represents one set
- For warmup + working sets on same line, create separate entries

Respond ONLY with valid JSON in the exact format specified."""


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


def build_example_workouts_prompt(
    plan_name: str,
    plan_description: str,
    profile: UserProfile,
) -> Tuple[str, str]:
    """Build prompt to generate 10 example workouts for a plan."""
    system = f"""{EXAMPLE_GENERATOR_SYSTEM}

CLIENT PROFILE:
{format_profile_context(profile)}

Respond with JSON in this format:
```json
{{
  "workouts": [
    {{
      "title": "Workout Title",
      "description": "Brief description of focus",
      "exercises": [
        {{"name": "Exercise", "sets": 3, "reps": "8", "weight": 100, "unit": "lbs"}}
      ]
    }}
  ]
}}
```"""

    user_message = f"""Generate 10 example workouts for this plan:

Plan: {plan_name}
Description: {plan_description}

These examples should show what workouts in this plan typically look like, with variety and progression."""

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

Respond with a title, your reasoning, then the workout in this exact JSON format:

```json
{{
  "title": "Descriptive Workout Title",
  "exercises": [
    {{
      "name": "Exercise Name",
      "sets": 3,
      "reps": "5",
      "weight": 135,
      "unit": "lbs",
      "is_warmup": false,
      "notes": "optional notes"
    }}
  ]
}}
```"""

    user_message = user_context if user_context else "Generate my workout for today."
    return system, user_message


def build_parsing_prompt(freeform_text: str, planned_exercises: str = "") -> Tuple[str, str]:
    system = f"""{WORKOUT_PARSER_SYSTEM}

Respond ONLY with valid JSON in this exact format:

```json
{{
  "exercises": [
    {{
      "name": "Full Exercise Name",
      "sets": 3,
      "reps": "5",
      "weight": 155,
      "unit": "lbs",
      "is_warmup": false,
      "notes": ""
    }}
  ]
}}
```"""

    context = ""
    if planned_exercises:
        context = f"The planned workout was:\n{planned_exercises}\n\nThe user's actual workout log:\n"

    user_message = f"{context}{freeform_text}"
    return system, user_message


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

    planned_str = "\n".join(
        f"- {ex.name}: {ex.sets}x{ex.reps} @ {ex.weight} {ex.unit}"
        for ex in planned
    )
    actual_str = "\n".join(
        f"- {ex.name}: {ex.sets}x{ex.reps} @ {ex.weight} {ex.unit}"
        for ex in actual
    )

    user_message = f"""Planned workout:
{planned_str}

Actual workout:
{actual_str}

{f"User notes: {notes}" if notes else ""}

Provide brief, encouraging feedback."""

    return system, user_message
