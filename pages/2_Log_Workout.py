import streamlit as st
from datetime import date

from database.repositories import SessionRepository, ExerciseRepository, PlanRepository
from services.workout_logger import WorkoutLogger
from models.domain import ExerciseEntry

st.set_page_config(page_title="Log Workout - Fitness AI", page_icon="💪")

st.header("Log Workout")

session_repo = SessionRepository()
exercise_repo = ExerciseRepository()
plan_repo = PlanRepository()
logger = WorkoutLogger()

# Check for active plans
plans = plan_repo.list_active()
if not plans:
    st.warning("Please create a plan first.")
    st.page_link("pages/5_Plans.py", label="Go to Plans", icon="📋")
    st.stop()

if "parsed_result" not in st.session_state:
    st.session_state.parsed_result = None

# Plan selection (required)
plan_options = {p.name: p for p in plans}
plan_names = list(plan_options.keys())

# Check if coming from Generate page with a specific plan
default_index = 0
if "log_plan_id" in st.session_state and st.session_state.log_plan_id:
    for i, plan in enumerate(plans):
        if plan.id == st.session_state.log_plan_id:
            default_index = i
            break
    # Clear the session state
    st.session_state.log_plan_id = None

selected_plan_name = st.selectbox(
    "Select a plan",
    options=plan_names,
    index=default_index,
    help="Choose which plan this workout is for",
)
selected_plan = plan_options[selected_plan_name]

# Check for queued workout
queued_session = plan_repo.get_queued_session(selected_plan.id)
queued_exercises = []
use_queued = False
prefill_text = ""

if queued_session:
    queued_exercises = exercise_repo.get_by_session(queued_session.id, entry_type="planned")
    prefill_text = "\n".join(ex.text for ex in queued_exercises)

    st.info(f"**{selected_plan_name}** has a queued workout: **{queued_session.title or 'Workout'}**")

    with st.expander("View queued workout", expanded=False):
        for ex in queued_exercises:
            st.write(f"- {ex.text}")

    mode = st.radio(
        "What would you like to log?",
        ["Log queued workout", "Log something else"],
        horizontal=True,
    )
    use_queued = mode == "Log queued workout"

    st.divider()

# Workout title input
workout_title = st.text_input("Workout title", value=queued_session.title if queued_session else "Workout")

# Freeform input
st.subheader("What did you do?")

if use_queued:
    st.markdown("The queued workout has been pre-filled. Edit as needed to match what you actually did.")
else:
    st.markdown(
        """
Enter your workout - exercises, notes, comments, anything:
```
Felt tired today but pushed through
DL 3x5 @ 155
Bench was hard
DBBench 3x10 @ 40s
Pull ups: 7, 4, 3
```
"""
    )

freeform = st.text_area(
    "Workout log",
    value=prefill_text if use_queued else "",
    placeholder="DL 3x5 @ 155\nBench 3x8 @ 95\nFelt strong today",
    height=200,
    label_visibility="collapsed",
)

if st.button("Parse Workout"):
    if not freeform.strip():
        st.error("Please enter your workout first")
    else:
        with st.spinner("Parsing your workout..."):
            try:
                exercises, notes = logger.parse_freeform(
                    freeform,
                    queued_exercises if use_queued else None
                )
                st.session_state.parsed_result = {"exercises": exercises, "notes": notes}
            except Exception as e:
                st.error(f"Error parsing workout: {e}")

if st.session_state.parsed_result:
    result = st.session_state.parsed_result
    st.divider()
    st.subheader("Confirm Workout")

    st.markdown("**Exercises** (edit if needed, one per line):")
    exercise_text = "\n".join(ex.text for ex in result["exercises"])
    edited_text = st.text_area(
        "Exercises",
        value=exercise_text,
        height=200,
        label_visibility="collapsed",
        key="confirm_exercises",
    )

    edited_exercises = [
        ExerciseEntry(text=line.strip(), entry_type="actual")
        for line in edited_text.split('\n')
        if line.strip()
    ]

    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        duration = st.number_input("Duration (minutes)", min_value=0, value=0)
    with col2:
        # Pre-populate notes from LLM extraction
        notes = st.text_area(
            "Notes",
            value=result.get("notes", ""),
            placeholder="How did it feel? Any observations?",
            height=100,
        )

    if st.button("Save Workout", type="primary"):
        with st.spinner("Saving and generating feedback..."):
            if use_queued and queued_session:
                # Complete existing queued session
                session = logger.complete_session(
                    queued_session.id,
                    edited_exercises,
                    notes=notes,
                    duration=duration if duration > 0 else None,
                )
            else:
                # Create new session for the plan
                session = logger.create_adhoc_session(
                    edited_exercises,
                    title=workout_title,
                    plan_id=selected_plan.id,
                    notes=notes,
                    duration=duration if duration > 0 else None,
                )

            # Clear the queue for this plan
            plan_repo.clear_queue(selected_plan.id)

            st.session_state.parsed_result = None

            st.success("Workout logged!")

            try:
                feedback = logger.generate_feedback(session)
                st.subheader("Coach Feedback")
                st.write(feedback)
            except Exception as e:
                st.warning(f"Couldn't generate feedback: {e}")

            st.balloons()
