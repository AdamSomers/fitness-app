#!/usr/bin/env python3
"""Seed the database with test data for development."""

import sys
from datetime import date, datetime, timedelta
from pathlib import Path

from database.connection import init_db, get_connection, DB_PATH
from database.repositories import ProfileRepository, SessionRepository, ExerciseRepository, PlanRepository
from models.domain import UserProfile, WorkoutSession, ExerciseEntry, Plan


def clear_database():
    """Delete and recreate the database."""
    if DB_PATH.exists():
        DB_PATH.unlink()
        print("Deleted existing database")
    init_db()
    print("Created fresh database")


def seed_profile():
    """Seed user profile based on project-overview examples."""
    repo = ProfileRepository()
    profile = UserProfile(
        goals="Build strength, recomp (lose fat while building muscle). Currently on paternity leave with more time for training.",
        equipment="Squat rack, flat bench, adjustable dumbbells (up to 50 lbs), pull-up bar, resistance bands",
        injuries="Lower back sensitivity - need to warm up properly before heavy deadlifts. Avoid excessive overhead pressing volume.",
        preferences="Prefer compound movements. Like to track PRs. Morning workouts. Usually have 45-60 mins.",
    )
    repo.upsert(profile)
    print("Seeded user profile")


def seed_plans():
    """Seed training plans."""
    repo = PlanRepository()

    plans = [
        Plan(
            name="Strength Building",
            description="""A progressive strength training program focusing on the main compound lifts.

Training split: Lower/Upper/Full body rotation
Focus: Squat, Bench, Deadlift, Row, Overhead Press
Rep ranges: 3-5 for main lifts, 8-12 for accessories
Progressive overload: Add 5 lbs when hitting all prescribed reps

Weekly schedule:
- Day 1: Lower body (squat focus)
- Day 2: Upper body (bench/row focus)
- Day 3: Full body (deadlift focus)
- Rest days as needed between sessions""",
            is_active=True,
        ),
        Plan(
            name="Morning Mobility",
            description="""Quick morning mobility and activation routine.

Duration: 15-20 minutes
Focus: Joint mobility, core activation, movement prep
Can be done daily or as a warmup before lifting

Typical flow:
- Cat-cow, bird dogs, dead bugs for spine
- Hip circles, 90/90 stretches for hips
- Shoulder circles, band pull-aparts for upper body""",
            is_active=True,
        ),
        Plan(
            name="Old 5x5 Program",
            description="Previous strength program - archived after switching to new split.",
            is_active=False,
        ),
        Plan(
            name="20-Mile Marathon Build",
            description="""A progressive 20-mile training plan designed for a returning marathoner targeting a 20-mile run at 8:00 pace by July. The athlete is rebuilding from a current baseline of 5-10 miles per week at 10:00 pace after a hiatus since their last marathon.

Goals:
- Complete 20 miles at 8:00 pace by July
- Rebuild aerobic base from current 5-10 miles/week at 10:00 pace
- Progressive volume building with targeted pace work

Training Structure (5 days/week):
- Monday: Easy run (45-50 min)
- Tuesday: Tempo/interval workout (45-60 min)
- Wednesday: Rest or short strength (15-20 min)
- Thursday: Easy run (45-50 min)
- Friday: Easy recovery run (30-40 min)
- Weekend: Long run (building from 90 min to 2.5+ hours)

Key Principles:
- Aerobic base development first, then gradually introduce speed elements
- Weekday sessions limited to ~1 hour
- Weekend long runs can extend up to 3 hours
- One rest day per week
- All workouts include warm-up (stretching, light muscle/joint prep) and post-workout stretching

Strength Training (1-2x/week, 15-20 min max):
- Focus on injury prevention
- Equipment: adjustable dumbbells, squat rack, flat bench, mat
- Short, focused sessions only

Progression:
- Gradually build weekly volume
- Long run builds from 90 min toward 2.5+ hours
- Pace work progresses from 10:00 toward 8:00 target""",
            is_active=True,
        ),
    ]

    plan_ids = {}
    for plan in plans:
        plan_id = repo.create(plan)
        plan_ids[plan.name] = plan_id
        status = "active" if plan.is_active else "archived"
        print(f"Seeded plan: {plan.name} ({status})")

    return plan_ids


def seed_workouts(plan_ids):
    """Seed 2 weeks of workout history."""
    session_repo = SessionRepository()
    exercise_repo = ExerciseRepository()

    strength_plan_id = plan_ids.get("Strength Building")

    # Define workout templates with text-based exercises
    workouts = [
        # Day 1: Lower - 14 days ago
        {
            "date": date.today() - timedelta(days=14),
            "plan_id": strength_plan_id,
            "title": "Lower Body - Squat Focus",
            "status": "completed",
            "duration_minutes": 55,
            "notes": "Felt good, squats moving well",
            "exercises": [
                "Warmup: Squat 1x5 @ 135 lbs",
                "Squat: 3x5 @ 155 lbs",
                "Romanian Deadlift: 3x8 @ 115 lbs",
                "Bulgarian Split Squat: 3x8 @ 15 lbs each",
                "Plank: 2x60 seconds",
            ],
        },
        # Day 2: Upper - 12 days ago
        {
            "date": date.today() - timedelta(days=12),
            "plan_id": strength_plan_id,
            "title": "Upper Body - Bench Day",
            "status": "completed",
            "duration_minutes": 50,
            "notes": "Bench PR attempt next week",
            "exercises": [
                "Warmup: Bench Press 2x8 @ 65 lbs",
                "Warmup: Bench Press 1x5 @ 95 lbs",
                "Bench Press: 4x5 @ 105 lbs",
                "Barbell Bent-Over Row: 3x8 @ 95 lbs",
                "Pull-ups (Band Assisted): 7, 4, 3 reps",
                "Dumbbell Overhead Press: 3x10 @ 25 lbs each",
            ],
        },
        # Day 3: Full - 10 days ago
        {
            "date": date.today() - timedelta(days=10),
            "plan_id": strength_plan_id,
            "title": "Full Body - Deadlift Focus",
            "status": "completed",
            "duration_minutes": 60,
            "notes": "Full body day, kept intensity moderate",
            "exercises": [
                "Warmup: Deadlift 1x5 @ 115 lbs",
                "Warmup: Deadlift 1x5 @ 135 lbs",
                "Deadlift: 3x5 @ 155 lbs",
                "Dumbbell Bench Press: 3x10 @ 40 lbs each",
                "Dumbbell Row: 3x8 @ 35 lbs",
                "Walking Lunges: 3x20 steps @ 20 lbs",
                "Bicycle Crunches: 3x50",
            ],
        },
        # Day 4: Lower - 7 days ago
        {
            "date": date.today() - timedelta(days=7),
            "plan_id": strength_plan_id,
            "title": "Lower Body - Heavy Squats",
            "status": "completed",
            "duration_minutes": 52,
            "notes": "Progressed squat weight",
            "exercises": [
                "Warmup: Squat 1x5 @ 115 lbs",
                "Warmup: Squat 1x5 @ 135 lbs",
                "Squat: 3x5 @ 160 lbs",
                "Romanian Deadlift: 3x8 @ 125 lbs",
                "Bulgarian Split Squat: 3x8 @ 20 lbs each",
                "Dead Bugs: 2x10 each side",
            ],
        },
        # Day 5: Upper - 5 days ago
        {
            "date": date.today() - timedelta(days=5),
            "plan_id": strength_plan_id,
            "title": "Upper Body - Push/Pull",
            "status": "completed",
            "duration_minutes": 48,
            "notes": "Bench felt strong, rows need work",
            "exercises": [
                "Warmup: Bench Press 1x10 @ 95 lbs",
                "Bench Press: 3x5 @ 120 lbs",
                "Barbell Bent-Over Row: 3x5 @ 115 lbs (failed at 4 on last set)",
                "Pull-ups (Band Assisted): 5, 5, 4 reps",
                "Dumbbell Overhead Press: 3x10 @ 30 lbs each",
                "Dumbbell Curl: 3x10 @ 25 lbs each",
            ],
        },
        # Day 6: Full - 3 days ago
        {
            "date": date.today() - timedelta(days=3),
            "plan_id": strength_plan_id,
            "title": "Full Body - Deadlift PR Day",
            "status": "completed",
            "duration_minutes": 58,
            "notes": "Deadlift PR! 165x5",
            "exercises": [
                "Warmup: Deadlift 1x5 @ 115 lbs",
                "Warmup: Deadlift 1x5 @ 135 lbs",
                "Deadlift: 1x5 @ 155 lbs",
                "Deadlift: 2x5 @ 165 lbs (PR!)",
                "Dumbbell Bench Press: 3x10 @ 40 lbs each",
                "Dumbbell Row: 3x8 @ 40 lbs",
                "Plank: 2x60 seconds",
                "Bird Dogs: 2x10 each side",
            ],
        },
    ]

    for workout in workouts:
        # Create session
        session = WorkoutSession(
            date=workout["date"],
            plan_id=workout["plan_id"],
            title=workout["title"],
            status=workout["status"],
            duration_minutes=workout["duration_minutes"],
            notes=workout["notes"],
            completed_at=datetime.combine(workout["date"], datetime.min.time()) + timedelta(hours=8),
        )
        session_id = session_repo.create(session)

        # Create exercises
        exercises = []
        for i, text in enumerate(workout["exercises"]):
            entry = ExerciseEntry(
                text=text,
                order_index=i,
            )
            exercises.append(entry)

        exercise_repo.bulk_create(session_id, exercises, entry_type="planned")
        exercise_repo.bulk_create(session_id, exercises, entry_type="actual")

        print(f"Seeded workout: {workout['date']} - {workout['title']}")

    print(f"Seeded {len(workouts)} workouts")


def main():
    reset = "--reset" in sys.argv

    if reset:
        clear_database()
    else:
        init_db()

    seed_profile()
    plan_ids = seed_plans()
    seed_workouts(plan_ids)

    print("\nDone! Refresh the app to see seeded data.")


if __name__ == "__main__":
    main()
