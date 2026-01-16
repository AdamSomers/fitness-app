import streamlit as st
from datetime import date, timedelta, datetime

from services.history import HistoryService
from services.workout_logger import WorkoutLogger
from database.repositories import ExerciseRepository, PlanRepository
from models.domain import ExerciseEntry

st.set_page_config(page_title="History - Fitness AI", page_icon="💪")

st.header("Workout History")

history_service = HistoryService()
exercise_repo = ExerciseRepository()
plan_repo = PlanRepository()
workout_logger = WorkoutLogger()

# Initialize session state for import functionality
if "import_mode" not in st.session_state:
    st.session_state.import_mode = False
if "import_drafts" not in st.session_state:
    st.session_state.import_drafts = []
if "import_text" not in st.session_state:
    st.session_state.import_text = ""

# Filters
col1, col2 = st.columns(2)
with col1:
    start_date = st.date_input(
        "From",
        value=date.today() - timedelta(days=30),
    )
with col2:
    end_date = st.date_input(
        "To",
        value=date.today(),
    )

col3, col4 = st.columns(2)
with col3:
    status_filter = st.selectbox(
        "Status",
        ["All", "completed", "planned", "skipped"],
    )
with col4:
    # Plan filter
    plans = plan_repo.list_all()
    plan_options = {"All plans": None}
    plan_options.update({p.name: p.id for p in plans})
    selected_plan = st.selectbox(
        "Plan",
        options=list(plan_options.keys()),
    )
    selected_plan_id = plan_options[selected_plan]

sessions = history_service.get_sessions(
    start_date=start_date,
    end_date=end_date,
    status=status_filter if status_filter != "All" else None,
    plan_id=selected_plan_id,
)

if not sessions:
    st.info("No workouts found for this period.")
else:
    st.write(f"**{len(sessions)} workouts found**")

    for session in sessions:
        status_emoji = {"completed": "✅", "planned": "📋", "skipped": "⏭️"}.get(
            session.status, "❓"
        )

        title_display = session.title or "Workout"
        plan_display = f" - {session.plan_name}" if session.plan_name else ""

        with st.expander(
            f"{status_emoji} {session.date} - {title_display}{plan_display} ({session.status})"
        ):
            if session.duration_minutes:
                st.write(f"**Duration:** {session.duration_minutes} minutes")
            if session.notes:
                st.write(f"**Notes:** {session.notes}")
            if session.user_context:
                st.write(f"**Context:** {session.user_context}")

            actual = exercise_repo.get_by_session(session.id, entry_type="actual")
            planned = exercise_repo.get_by_session(session.id, entry_type="planned")

            if actual:
                st.markdown("**Actual Exercises:**")
                for ex in actual:
                    st.write(f"- {ex.text}")
            elif planned:
                st.markdown("**Planned Exercises:**")
                for ex in planned:
                    st.write(f"- {ex.text}")

            if session.llm_reasoning:
                with st.expander("Trainer's reasoning"):
                    st.write(session.llm_reasoning)

# Import section
st.divider()
st.subheader("Add Workout History")

if st.button("Import Workouts", type="secondary"):
    st.session_state.import_mode = True
    st.session_state.import_drafts = []

if st.session_state.import_mode:
    if not st.session_state.import_drafts:
        # Show input form
        placeholder_text = """Thursday Jan 15 2025
Duration 1h5m
DL 3x5 @ 155 plus WU @ 115
DBBench 3x10 @ 40s
BBRow 3x10 @ 95
Walking lunges 3x12/side @ 20s
Lat raises 3x15 @ 10s
Dead bugs 2x10/side
Bird dogs 2x10/side
Side plank 45s/side"""

        import_text = st.text_area(
            "Paste your workout history",
            value=st.session_state.import_text,
            height=300,
            placeholder=placeholder_text,
            help="Enter one or more workouts. Include dates, exercises, and optionally duration and notes.",
        )
        st.session_state.import_text = import_text

        col1, col2 = st.columns([1, 4])
        with col1:
            if st.button("Parse Workouts", type="primary", disabled=not import_text.strip()):
                with st.spinner("Parsing workouts..."):
                    try:
                        drafts = workout_logger.parse_import_text(import_text)
                        if drafts:
                            st.session_state.import_drafts = drafts
                            st.rerun()
                        else:
                            st.error("No workouts found in the text. Please check the format.")
                    except Exception as e:
                        st.error(f"Error parsing workouts: {e}")
        with col2:
            if st.button("Cancel"):
                st.session_state.import_mode = False
                st.session_state.import_text = ""
                st.rerun()
    else:
        # Show draft workouts for review
        st.info(f"Found {len(st.session_state.import_drafts)} workout(s). Review and edit before importing.")

        # Plan selection for all imports
        import_plans = plan_repo.list_all()
        if not import_plans:
            st.warning("Create a plan first before importing workouts.")
        else:
            import_plan_options = {p.name: p.id for p in import_plans}
            selected_import_plan = st.selectbox(
                "Assign to plan",
                options=list(import_plan_options.keys()),
                key="import_plan_select",
            )
            import_plan_id = import_plan_options[selected_import_plan]

            drafts_to_remove = []

            for i, draft in enumerate(st.session_state.import_drafts):
                with st.expander(f"Workout {i + 1}: {draft.get('title', 'Workout')} - {draft.get('date', 'Unknown date')}", expanded=True):
                    col1, col2, col3 = st.columns([2, 2, 1])

                    with col1:
                        # Parse date string to date object
                        try:
                            draft_date = datetime.strptime(draft.get("date", ""), "%Y-%m-%d").date()
                        except ValueError:
                            draft_date = date.today()

                        new_date = st.date_input(
                            "Date",
                            value=draft_date,
                            key=f"import_date_{i}",
                        )
                        draft["date"] = new_date.isoformat()

                    with col2:
                        duration = draft.get("duration_minutes") or 0
                        estimated = draft.get("duration_estimated", False)
                        duration_label = "Duration (minutes)" + (" *(estimated)*" if estimated else "")
                        new_duration = st.number_input(
                            duration_label,
                            value=duration,
                            min_value=0,
                            max_value=300,
                            key=f"import_duration_{i}",
                        )
                        draft["duration_minutes"] = new_duration if new_duration > 0 else None

                    with col3:
                        if st.button("Remove", key=f"import_remove_{i}"):
                            drafts_to_remove.append(i)

                    new_title = st.text_input(
                        "Title",
                        value=draft.get("title", "Workout"),
                        key=f"import_title_{i}",
                    )
                    draft["title"] = new_title

                    exercises_text = "\n".join(draft.get("exercises", []))
                    new_exercises = st.text_area(
                        "Exercises (one per line)",
                        value=exercises_text,
                        height=150,
                        key=f"import_exercises_{i}",
                    )
                    draft["exercises"] = [e.strip() for e in new_exercises.split("\n") if e.strip()]

                    new_notes = st.text_input(
                        "Notes",
                        value=draft.get("notes", ""),
                        key=f"import_notes_{i}",
                    )
                    draft["notes"] = new_notes

            # Remove marked drafts
            for i in sorted(drafts_to_remove, reverse=True):
                st.session_state.import_drafts.pop(i)
                st.rerun()

            # Import buttons
            st.divider()
            col1, col2, col3 = st.columns([1, 1, 3])

            with col1:
                if st.button("Import All", type="primary", disabled=len(st.session_state.import_drafts) == 0):
                    success_count = 0
                    for draft in st.session_state.import_drafts:
                        try:
                            exercises = [
                                ExerciseEntry(text=ex, entry_type="actual")
                                for ex in draft.get("exercises", [])
                            ]
                            workout_date = datetime.strptime(draft["date"], "%Y-%m-%d").date()

                            workout_logger.create_adhoc_session(
                                actual_exercises=exercises,
                                title=draft.get("title", "Workout"),
                                plan_id=import_plan_id,
                                notes=draft.get("notes", ""),
                                duration=draft.get("duration_minutes"),
                                workout_date=workout_date,
                            )
                            success_count += 1
                        except Exception as e:
                            st.error(f"Error importing workout: {e}")

                    if success_count > 0:
                        st.success(f"Successfully imported {success_count} workout(s)!")
                        st.session_state.import_mode = False
                        st.session_state.import_drafts = []
                        st.session_state.import_text = ""
                        st.rerun()

            with col2:
                if st.button("Cancel Import"):
                    st.session_state.import_mode = False
                    st.session_state.import_drafts = []
                    st.session_state.import_text = ""
                    st.rerun()
