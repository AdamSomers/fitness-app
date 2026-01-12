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

# Check for a planned workout
planned = session_repo.get_latest_planned()

if "parsed_result" not in st.session_state:
    st.session_state.parsed_result = None

# Mode selection
if planned:
    mode = st.radio(
        "What would you like to log?",
        ["Log planned workout", "Log a different workout"],
        horizontal=True,
    )
    use_planned = mode == "Log planned workout"
else:
    use_planned = False
    st.info("No planned workout found. Log your workout below.")

# Show planned workout details if using it
planned_exercises = []
if use_planned and planned:
    title_display = planned.title or "Workout"
    plan_display = f" ({planned.plan_name})" if planned.plan_name else ""
    st.subheader(f"Planned: {planned.date} - {title_display}{plan_display}")
    planned_exercises = exercise_repo.get_by_session(planned.id, entry_type="planned")

    with st.expander("View planned workout", expanded=False):
        for ex in planned_exercises:
            st.write(f"- {ex.text}")

    st.divider()

# Ad-hoc workout options (plan and title)
if not use_planned:
    col1, col2 = st.columns(2)
    with col1:
        plans = plan_repo.list_active()
        plan_options = {"No plan": None}
        plan_options.update({p.name: p.id for p in plans})
        selected_plan_name = st.selectbox(
            "Plan (optional)",
            options=list(plan_options.keys()),
        )
        selected_plan_id = plan_options[selected_plan_name]
    with col2:
        workout_title = st.text_input("Workout title", value="Workout")

    st.divider()

# Freeform input
st.subheader("What did you do?")
st.markdown(
    """
Enter your workout - exercises, notes, comments, anything:
```
Felt tired today but pushed through
DL 3x5 @ 155
Bench was hard
DBBench 3x10 @ 40s
Pull ups: 7, 4, 3
Had to cut it short
```
"""
)

freeform = st.text_area(
    "Workout log",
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
                    planned_exercises if use_planned else None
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
            if use_planned and planned:
                # Complete existing planned session
                session = logger.complete_session(
                    planned.id,
                    edited_exercises,
                    notes=notes,
                    duration=duration if duration > 0 else None,
                )
            else:
                # Create new ad-hoc session
                session = logger.create_adhoc_session(
                    edited_exercises,
                    title=workout_title,
                    plan_id=selected_plan_id,
                    notes=notes,
                    duration=duration if duration > 0 else None,
                )

            st.session_state.parsed_result = None

            st.success("Workout logged!")

            try:
                feedback = logger.generate_feedback(session)
                st.subheader("Coach Feedback")
                st.write(feedback)
            except Exception as e:
                st.warning(f"Couldn't generate feedback: {e}")

            st.balloons()
