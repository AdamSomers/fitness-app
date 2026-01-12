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

    # Define workout templates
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
                ("Squat", 5, "5", 135, "lbs", True),
                ("Squat", 3, "5,5,5", 155, "lbs", False),
                ("Romanian Deadlift", 3, "8", 115, "lbs", False),
                ("Bulgarian Split Squat", 3, "8", 15, "lbs", False),
                ("Plank", 2, "60", None, "seconds", False),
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
                ("Bench Press", 2, "8", 65, "lbs", True),
                ("Bench Press", 1, "5", 95, "lbs", True),
                ("Bench Press", 4, "5", 105, "lbs", False),
                ("Barbell Bent-Over Row", 3, "8", 95, "lbs", False),
                ("Pull-ups (Band Assisted)", 3, "7,4,3", None, "bodyweight", False),
                ("Dumbbell Overhead Press", 3, "10", 25, "lbs", False),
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
                ("Deadlift", 1, "5", 115, "lbs", True),
                ("Deadlift", 1, "5", 135, "lbs", True),
                ("Deadlift", 3, "5", 155, "lbs", False),
                ("Dumbbell Bench Press", 3, "10", 40, "lbs", False),
                ("Dumbbell Row", 3, "8", 35, "lbs", False),
                ("Walking Lunges", 3, "20", 20, "lbs", False),
                ("Bicycle Crunches", 1, "150", None, "bodyweight", False),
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
                ("Squat", 1, "5", 115, "lbs", True),
                ("Squat", 1, "5", 135, "lbs", True),
                ("Squat", 3, "5,5,5", 160, "lbs", False),
                ("Romanian Deadlift", 3, "8", 125, "lbs", False),
                ("Bulgarian Split Squat", 3, "8", 20, "lbs", False),
                ("Dead Bugs", 2, "10", None, "bodyweight", False),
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
                ("Bench Press", 1, "10", 95, "lbs", True),
                ("Bench Press", 3, "5", 120, "lbs", False),
                ("Barbell Bent-Over Row", 3, "5", 115, "lbs", False, "failed at 4 on last set"),
                ("Pull-ups (Band Assisted)", 3, "5,5,4", None, "bodyweight", False),
                ("Dumbbell Overhead Press", 3, "10", 30, "lbs", False),
                ("Dumbbell Curl", 3, "10", 25, "lbs", False),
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
                ("Deadlift", 1, "5", 115, "lbs", True),
                ("Deadlift", 1, "5", 135, "lbs", True),
                ("Deadlift", 1, "5", 155, "lbs", False),
                ("Deadlift", 2, "5", 165, "lbs", False, "PR!"),
                ("Dumbbell Bench Press", 3, "10", 40, "lbs", False),
                ("Dumbbell Row", 3, "8", 40, "lbs", False),
                ("Plank", 1, "120", None, "seconds", False),
                ("Bird Dogs", 2, "10", None, "bodyweight", False),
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

        # Create exercises (both planned and actual are the same for seeded data)
        exercises = []
        for i, ex_data in enumerate(workout["exercises"]):
            notes = ex_data[6] if len(ex_data) > 6 else None
            entry = ExerciseEntry(
                name=ex_data[0],
                sets=ex_data[1],
                reps=ex_data[2],
                weight=ex_data[3],
                unit=ex_data[4],
                is_warmup=ex_data[5],
                notes=notes,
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
