"""Sample LLM responses for testing parsers and services."""

WORKOUT_GENERATION_RESPONSE = """TITLE: Lower Body Strength Day

REASONING: Based on your recent workout history, you completed upper body work two days ago. Today we'll focus on lower body with compound movements. Your squat has been progressing well, so we'll increase the weight by 5 lbs.

EXERCISES:
- Warmup: Squat 2x10 @ 45 lbs
- Squat: 3x5 @ 160 lbs
- Romanian Deadlift: 3x8 @ 115 lbs
- Bulgarian Split Squats: 3x8 each leg @ bodyweight
- Calf Raises: 3x15 @ 50 lbs"""

WORKOUT_GENERATION_NO_TITLE = """REASONING: Quick recovery workout.

EXERCISES:
- Light jog 10 min
- Stretching"""

WORKOUT_GENERATION_BULLET_VARIATIONS = """TITLE: Mixed Bullet Test

REASONING: Testing different bullet formats.

EXERCISES:
* Exercise with asterisk
- Exercise with dash
• Exercise with bullet"""

WORKOUT_LOG_RESPONSE = """EXERCISES:
- Deadlift: 3x5 @ 155 lbs
- Barbell Row: 3x8 @ 95 lbs
- Pull-ups: 8, 6, 5 reps

NOTES: Grip was fatiguing on last set of deadlifts. Consider using chalk next time. Overall felt strong."""

WORKOUT_LOG_EMPTY_NOTES = """EXERCISES:
- Squat: 3x5 @ 155 lbs
- Leg Press: 3x10 @ 200 lbs

NOTES:"""

WORKOUT_LOG_SAME_LINE_NOTES = """EXERCISES:
- Bench Press: 3x5 @ 135 lbs

NOTES: Quick note here"""

WORKOUT_LOG_MULTILINE_NOTES = """EXERCISES:
- Test Exercise: 3x5

NOTES: First note line.
Second note line.
Third note line."""

PLAN_EXTRACTION_RESPONSE = '''Here's the plan extracted:

```json
{
  "name": "5x5 Linear Progression",
  "description": "A beginner-friendly strength program focused on compound movements. Train 3 days per week with alternating A/B workouts. Workout A: Squat, Bench, Row. Workout B: Squat, OHP, Deadlift. Add 5 lbs to upper body lifts and 10 lbs to lower body lifts each successful session."
}
```'''

PLAN_EXTRACTION_NO_BLOCK = '{"name": "Simple Plan", "description": "Basic workout routine"}'

PLAN_EXTRACTION_MISSING_FIELDS = '{"other": "data"}'

EXAMPLE_WORKOUTS_RESPONSE = """### Day 1 - Upper Body
- Bench Press: 3x5 @ 95 lbs
- Barbell Row: 3x5 @ 65 lbs
- Overhead Press: 3x8 @ 45 lbs

### Day 2 - Lower Body
- Squat: 3x5 @ 135 lbs
- Deadlift: 1x5 @ 155 lbs
- Leg Press: 3x10 @ 180 lbs

### Day 3 - Full Body
- Squat: 3x5 @ 140 lbs
- Bench Press: 3x5 @ 100 lbs
- Pull-ups: 3 sets to failure"""

# Workout import responses
WORKOUT_IMPORT_SINGLE = '''```json
{
  "workouts": [
    {
      "date": "2025-01-15",
      "title": "Strength Training",
      "duration_minutes": 65,
      "duration_estimated": false,
      "exercises": [
        "Deadlift: 3x5 @ 155 lbs (warmup @ 115 lbs)",
        "Dumbbell Bench Press: 3x10 @ 40 lbs each",
        "Barbell Row: 3x10 @ 95 lbs",
        "Walking Lunges: 3x12 each side @ 20 lbs each",
        "Lateral Raises: 3x15 @ 10 lbs each",
        "Dead Bugs: 2x10 each side",
        "Bird Dogs: 2x10 each side",
        "Side Plank: 45 sec each side"
      ],
      "notes": ""
    }
  ]
}
```'''

WORKOUT_IMPORT_MULTIPLE = '''```json
{
  "workouts": [
    {
      "date": "2025-01-15",
      "title": "Upper Body Push",
      "duration_minutes": 45,
      "duration_estimated": true,
      "exercises": [
        "Bench Press: 3x5 @ 135 lbs",
        "Overhead Press: 3x8 @ 65 lbs",
        "Tricep Pushdowns: 3x12 @ 40 lbs"
      ],
      "notes": "Felt strong today"
    },
    {
      "date": "2025-01-13",
      "title": "Lower Body",
      "duration_minutes": 60,
      "duration_estimated": false,
      "exercises": [
        "Squat: 3x5 @ 155 lbs",
        "Romanian Deadlift: 3x8 @ 115 lbs",
        "Leg Press: 3x10 @ 200 lbs"
      ],
      "notes": ""
    }
  ]
}
```'''

WORKOUT_IMPORT_MINIMAL = '''```json
{
  "workouts": [
    {
      "date": "2025-01-10",
      "exercises": ["Squat: 3x5 @ 135 lbs"]
    }
  ]
}
```'''
