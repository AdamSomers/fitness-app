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

if "parsed_exercises" not in st.session_state:
    st.session_state.parsed_exercises = None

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
            weight_str = f" @ {ex.weight} {ex.unit}" if ex.weight else ""
            warmup_str = " (warmup)" if ex.is_warmup else ""
            st.write(f"- {ex.name}: {ex.sets}x{ex.reps}{weight_str}{warmup_str}")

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
Enter your workout in freeform text. Examples:
- `DL 3x5 @ 155`
- `DBBench 3x10 @ 40s`
- `Squat 115 135 155 155` (ramping sets)
- `Pull ups: 7, 4, 3`
"""
)

freeform = st.text_area(
    "Workout log",
    placeholder="DL 3x5 @ 155\nDBBench 3x10 @ 40s\nPull ups: 7, 4, 3",
    height=150,
    label_visibility="collapsed",
)

if st.button("Parse Workout"):
    if not freeform.strip():
        st.error("Please enter your workout first")
    else:
        with st.spinner("Parsing your workout..."):
            try:
                parsed = logger.parse_freeform(
                    freeform,
                    planned_exercises if use_planned else None
                )
                st.session_state.parsed_exercises = parsed
            except Exception as e:
                st.error(f"Error parsing workout: {e}")

if st.session_state.parsed_exercises:
    st.divider()
    st.subheader("Confirm Exercises")
    st.markdown("Edit if the parsing wasn't quite right:")

    UNITS = ["lbs", "kg", "bodyweight", "seconds"]

    # Column headers
    header_cols = st.columns([3, 1, 1, 1, 1, 2])
    header_cols[0].markdown("**Exercise**")
    header_cols[1].markdown("**Sets**")
    header_cols[2].markdown("**Reps**")
    header_cols[3].markdown("**Weight**")
    header_cols[4].markdown("**Unit**")
    header_cols[5].markdown("**Notes**")

    edited_exercises = []
    for i, ex in enumerate(st.session_state.parsed_exercises):
        with st.container():
            cols = st.columns([3, 1, 1, 1, 1, 2])
            with cols[0]:
                name = st.text_input("Exercise", value=ex.name, key=f"actual_name_{i}", label_visibility="collapsed")
            with cols[1]:
                sets = st.number_input("Sets", value=ex.sets or 1, min_value=1, key=f"actual_sets_{i}", label_visibility="collapsed")
            with cols[2]:
                reps = st.text_input("Reps", value=ex.reps or "", key=f"actual_reps_{i}", label_visibility="collapsed")
            with cols[3]:
                weight = st.number_input("Weight", value=float(ex.weight or 0), min_value=0.0, step=5.0, key=f"actual_weight_{i}", label_visibility="collapsed")
            with cols[4]:
                unit_index = UNITS.index(ex.unit) if ex.unit in UNITS else 0
                unit = st.selectbox("Unit", UNITS, index=unit_index, key=f"actual_unit_{i}", label_visibility="collapsed")
            with cols[5]:
                ex_notes = st.text_input("Notes", value=ex.notes or "", key=f"actual_notes_{i}", label_visibility="collapsed", placeholder="e.g. failed last rep")

            edited_exercises.append(
                ExerciseEntry(
                    name=name,
                    sets=sets,
                    reps=reps,
                    weight=weight if weight > 0 else None,
                    unit=unit,
                    is_warmup=ex.is_warmup,
                    notes=ex_notes if ex_notes else None,
                    entry_type="actual",
                )
            )

    st.divider()
    col1, col2 = st.columns(2)
    with col1:
        duration = st.number_input("Duration (minutes)", min_value=0, value=0)
    with col2:
        notes = st.text_input("Any notes?", placeholder="Felt strong, low energy, etc.")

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

            st.session_state.parsed_exercises = None

            st.success("Workout logged!")

            try:
                feedback = logger.generate_feedback(session)
                st.subheader("Coach Feedback")
                st.write(feedback)
            except Exception as e:
                st.warning(f"Couldn't generate feedback: {e}")

            st.balloons()
