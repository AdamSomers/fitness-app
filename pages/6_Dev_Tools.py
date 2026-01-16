import streamlit as st
from datetime import date, timedelta

from database.repositories import ProfileRepository, PlanRepository, SessionRepository, ExerciseRepository
from services.data_transfer import DataTransferService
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

# === DATA EXPORT/IMPORT (always available) ===
st.subheader("Data Export/Import")

# Initialize session state
if "export_preview" not in st.session_state:
    st.session_state.export_preview = None
if "import_data" not in st.session_state:
    st.session_state.import_data = None
if "import_conflicts" not in st.session_state:
    st.session_state.import_conflicts = []
if "conflict_resolutions" not in st.session_state:
    st.session_state.conflict_resolutions = {}

data_service = DataTransferService()

tab1, tab2 = st.tabs(["Export", "Import"])

with tab1:
    st.markdown("Export all data (profile, plans, workouts) as JSON for backup or migration.")

    if st.button("Generate Export", type="primary", key="generate_export"):
        json_data = data_service.export_all()
        st.session_state.export_preview = json_data

    if st.session_state.export_preview:
        st.text_area("Preview", st.session_state.export_preview, height=300)
        st.download_button(
            "Download JSON",
            st.session_state.export_preview,
            "fitness_data_export.json",
            "application/json",
            type="primary",
        )

with tab2:
    st.markdown("Import data from a JSON export file.")

    # Step 1: Upload file
    uploaded_file = st.file_uploader("Upload JSON file", type=["json"])

    if uploaded_file and not st.session_state.import_data:
        json_str = uploaded_file.read().decode("utf-8")
        data, errors = data_service.validate_import_file(json_str)

        if errors:
            for error in errors:
                st.error(error)
        else:
            st.session_state.import_data = data
            st.session_state.import_conflicts = data_service.detect_conflicts(data)
            st.rerun()

    # Step 2: Show conflicts and get resolutions
    if st.session_state.import_data:
        data = st.session_state.import_data
        conflicts = st.session_state.import_conflicts

        # Summary
        profile_count = 1 if data.get("profile") else 0
        plans_count = len(data.get("plans", []))
        sessions_count = len(data.get("sessions", []))

        st.info(f"""
        **Import Summary:**
        - Profile: {"Yes" if data.get("profile") else "No"}
        - Plans: {plans_count}
        - Sessions: {sessions_count}
        - Conflicts detected: {len(conflicts)}
        """)

        # Conflict resolution UI
        if conflicts:
            st.warning(f"{len(conflicts)} conflict(s) detected. Choose how to handle each:")

            for i, conflict in enumerate(conflicts):
                with st.expander(f"{conflict.entity_type.title()}: {conflict.existing_name}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown("**Existing:**")
                        st.json(conflict.existing_data)
                    with col2:
                        st.markdown("**Importing:**")
                        st.json(conflict.imported_data)

                    # Generate conflict key
                    if conflict.entity_type == "profile":
                        key = "profile"
                    elif conflict.entity_type == "plan":
                        key = f"plan:{conflict.existing_name}"
                    else:
                        imported_date = conflict.imported_data.get("date", "")
                        imported_title = conflict.imported_data.get("title", "Workout")
                        key = f"session:{imported_date}:{imported_title}"

                    resolution = st.radio(
                        "Action",
                        ["Overwrite existing", "Skip (keep existing)"],
                        key=f"conflict_{i}",
                        horizontal=True,
                    )
                    st.session_state.conflict_resolutions[key] = (
                        "overwrite" if "Overwrite" in resolution else "skip"
                    )

        # Import buttons
        col1, col2 = st.columns([1, 4])
        with col1:
            if st.button("Import Data", type="primary"):
                result = data_service.import_data(
                    data,
                    st.session_state.conflict_resolutions
                )

                st.success(f"""
                **Import Complete:**
                - Profiles: {result.profiles_imported}
                - Plans: {result.plans_imported} imported, {result.plans_skipped} skipped
                - Sessions: {result.sessions_imported} imported, {result.sessions_skipped} skipped
                - Exercises: {result.exercises_imported}
                """)

                if result.errors:
                    for error in result.errors:
                        st.error(error)

                # Clear state
                st.session_state.import_data = None
                st.session_state.import_conflicts = []
                st.session_state.conflict_resolutions = {}

        with col2:
            if st.button("Cancel Import"):
                st.session_state.import_data = None
                st.session_state.import_conflicts = []
                st.session_state.conflict_resolutions = {}
                st.rerun()

# === PLAN ROLLOUT SIMULATION (requires profile and plan) ===
st.divider()
st.subheader("Plan Rollout Simulation")
st.markdown("""
Generate a sequence of workouts to see how a plan evolves over time.
Each workout is generated with context of previous workouts as if they were completed.
**Note:** This doesn't save anything to the database - it's just a preview.
""")

profile = profile_repo.get()
plans = plan_repo.list_active()

if not profile:
    st.warning("Set up a profile first to use this feature.")
elif not plans:
    st.warning("Create a plan first to use this feature.")
else:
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
