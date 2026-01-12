import streamlit as st
from datetime import date, timedelta

from database.repositories import ProfileRepository, PlanRepository, SessionRepository, ExerciseRepository
from llm.client import generate_completion
from llm.prompts import build_generation_prompt
from llm.parsers import parse_workout_plan
from models.domain import WorkoutSession, ExerciseEntry, UserProfile

st.set_page_config(page_title="Dev Tools - Fitness AI", page_icon="🔧", layout="wide")

st.header("Dev Tools")
st.caption("Testing and development utilities")

profile_repo = ProfileRepository()
plan_repo = PlanRepository()
session_repo = SessionRepository()
exercise_repo = ExerciseRepository()

profile = profile_repo.get()
if not profile:
    st.warning("Set up a profile first.")
    st.stop()

st.subheader("Plan Rollout Simulation")
st.markdown("""
Generate a sequence of workouts to see how a plan evolves over time.
Each workout is generated with context of previous workouts as if they were completed.
**Note:** This doesn't save anything to the database - it's just a preview.
""")

# Plan selection
plans = plan_repo.list_active()
if not plans:
    st.warning("Create a plan first.")
    st.stop()

plan_options = {p.name: p for p in plans}
selected_plan_name = st.selectbox("Select plan", options=list(plan_options.keys()))
selected_plan = plan_options[selected_plan_name]

col1, col2 = st.columns(2)
with col1:
    num_workouts = st.number_input("Number of workouts", min_value=1, max_value=30, value=7)
with col2:
    start_date = st.date_input("Start date", value=date.today())

if "rollout_workouts" not in st.session_state:
    st.session_state.rollout_workouts = None

if st.button("Generate Rollout", type="primary"):
    st.session_state.rollout_workouts = []

    # Build simulated history as we go
    simulated_history = []
    current_date = start_date

    progress = st.progress(0, text="Starting...")

    for i in range(num_workouts):
        progress.progress((i + 1) / num_workouts, text=f"Generating workout {i + 1} of {num_workouts}...")

        # Build history string from simulated workouts
        if simulated_history:
            history_lines = []
            for past in simulated_history:
                history_lines.append(f"## {past['date']} - {past['title']}")
                for ex in past['exercises']:
                    history_lines.append(f"- {ex}")
                history_lines.append("")
            history_str = "\n".join(history_lines)
        else:
            # Get real history for first workout
            history_str = session_repo.get_history_for_llm(limit=10, plan_id=selected_plan.id)

        # Generate workout
        system, user_msg = build_generation_prompt(
            profile=profile,
            plan=selected_plan,
            history=history_str,
            user_context="",
            today=current_date,
        )

        try:
            response = generate_completion(system, user_msg, max_tokens=2000)
            exercises, reasoning, title = parse_workout_plan(response)

            workout = {
                "date": current_date,
                "title": title,
                "reasoning": reasoning,
                "exercises": [ex.text for ex in exercises],
            }

            st.session_state.rollout_workouts.append(workout)
            simulated_history.append(workout)

        except Exception as e:
            st.error(f"Error generating workout {i + 1}: {e}")
            break

        # Move to next day (skip to next workout day, not literally every day)
        current_date += timedelta(days=1)

    progress.empty()
    st.rerun()

# Display results
if st.session_state.rollout_workouts:
    st.divider()
    st.subheader(f"Rollout Preview: {selected_plan_name}")
    st.info(f"Generated {len(st.session_state.rollout_workouts)} workouts starting from {start_date}")

    for i, workout in enumerate(st.session_state.rollout_workouts):
        with st.expander(f"**Day {i + 1}: {workout['date']} - {workout['title']}**", expanded=(i < 3)):
            if workout.get("reasoning"):
                st.caption(f"*{workout['reasoning']}*")

            for ex in workout["exercises"]:
                st.write(f"- {ex}")

    st.divider()

    # Option to save all workouts
    if st.button("Save All to Database", type="secondary"):
        saved_count = 0
        for workout in st.session_state.rollout_workouts:
            session = WorkoutSession(
                date=workout["date"],
                plan_id=selected_plan.id,
                title=workout["title"],
                status="planned",
                llm_reasoning=workout.get("reasoning"),
            )
            session_id = session_repo.create(session)

            exercises = [
                ExerciseEntry(text=ex, entry_type="planned")
                for ex in workout["exercises"]
            ]
            exercise_repo.bulk_create(session_id, exercises, entry_type="planned")
            saved_count += 1

        st.success(f"Saved {saved_count} workouts to database!")
        st.session_state.rollout_workouts = None
        st.rerun()

    if st.button("Clear"):
        st.session_state.rollout_workouts = None
        st.rerun()
