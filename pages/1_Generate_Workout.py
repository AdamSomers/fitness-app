import streamlit as st
from datetime import date

from database.repositories import ProfileRepository, SessionRepository, ExerciseRepository, PlanRepository
from services.workout_generator import WorkoutGenerator
from models.domain import ExerciseEntry

st.set_page_config(page_title="Generate Workout - Fitness AI", page_icon="💪")

st.header("Generate Today's Workout")

profile_repo = ProfileRepository()
session_repo = SessionRepository()
exercise_repo = ExerciseRepository()
plan_repo = PlanRepository()
generator = WorkoutGenerator()

profile = profile_repo.get()
if not profile or not profile.equipment:
    st.warning("Please set up your profile first for personalized workouts.")
    st.page_link("pages/4_Profile.py", label="Go to Profile", icon="👤")
    st.stop()

# Check for existing workout today
existing = session_repo.get_by_date(date.today())
if existing:
    if existing.status == "planned":
        st.info("You already have a planned workout for today.")
        exercises = exercise_repo.get_by_session(existing.id, entry_type="planned")

        title_display = existing.title or "Workout"
        if existing.plan_name:
            st.subheader(f"{title_display} ({existing.plan_name})")
        else:
            st.subheader(title_display)

        if existing.llm_reasoning:
            with st.expander("Why this workout?"):
                st.write(existing.llm_reasoning)

        for ex in exercises:
            weight_str = f" @ {ex.weight} {ex.unit}" if ex.weight else ""
            warmup_str = " (warmup)" if ex.is_warmup else ""
            st.write(f"- **{ex.name}**: {ex.sets}x{ex.reps}{weight_str}{warmup_str}")

        if st.button("Generate New Workout", type="secondary"):
            del st.session_state["generated_workout"]
            st.rerun()
        st.stop()

    elif existing.status == "completed":
        st.success("You've already completed today's workout!")
        if st.button("Generate Another Workout"):
            pass
        else:
            st.stop()

if "generated_workout" not in st.session_state:
    st.session_state.generated_workout = None

# Plan selection
plans = plan_repo.list_active()
plan_options = {"No plan": None}
plan_options.update({p.name: p.id for p in plans})

selected_plan_name = st.selectbox(
    "Select a plan",
    options=list(plan_options.keys()),
    help="Choose a training plan to generate a workout for, or 'No plan' for a general workout",
)
selected_plan_id = plan_options[selected_plan_name]

user_context = st.text_area(
    "Any context for today?",
    placeholder="e.g., 'Feeling tired', 'Want to focus on back', 'Only have 30 mins'",
    help="Optional - add any notes that should influence today's workout",
)

if st.button("Generate Workout", type="primary"):
    with st.spinner("Generating your personalized workout..."):
        try:
            session = generator.generate(plan_id=selected_plan_id, user_context=user_context)
            st.session_state.generated_workout = session
        except Exception as e:
            st.error(f"Error generating workout: {e}")

if st.session_state.generated_workout:
    session = st.session_state.generated_workout
    st.divider()

    # Editable title
    edited_title = st.text_input(
        "Workout Title",
        value=session.title or "Workout",
        help="Edit the workout title if needed",
    )

    if selected_plan_name != "No plan":
        st.caption(f"Plan: {selected_plan_name}")

    if session.llm_reasoning:
        with st.expander("Why this workout?", expanded=True):
            st.write(session.llm_reasoning)

    st.markdown("**Edit exercises below if needed:**")

    # Column headers
    header_cols = st.columns([3, 1, 1, 1, 1, 2])
    with header_cols[0]:
        st.caption("Exercise")
    with header_cols[1]:
        st.caption("Sets")
    with header_cols[2]:
        st.caption("Reps")
    with header_cols[3]:
        st.caption("Weight")
    with header_cols[4]:
        st.caption("Unit")
    with header_cols[5]:
        st.caption("Notes")

    UNITS = ["lbs", "kg", "bodyweight", "seconds"]

    edited_exercises = []
    for i, ex in enumerate(session.planned_exercises):
        with st.container():
            cols = st.columns([3, 1, 1, 1, 1, 2])
            with cols[0]:
                name = st.text_input("Exercise", value=ex.name, key=f"name_{i}", label_visibility="collapsed")
            with cols[1]:
                sets = st.number_input("Sets", value=ex.sets or 3, min_value=1, key=f"sets_{i}", label_visibility="collapsed")
            with cols[2]:
                reps = st.text_input("Reps", value=ex.reps or "5", key=f"reps_{i}", label_visibility="collapsed")
            with cols[3]:
                weight = st.number_input("Weight", value=float(ex.weight or 0), min_value=0.0, step=5.0, key=f"weight_{i}", label_visibility="collapsed")
            with cols[4]:
                unit_index = UNITS.index(ex.unit) if ex.unit in UNITS else 0
                unit = st.selectbox("Unit", UNITS, index=unit_index, key=f"unit_{i}", label_visibility="collapsed")
            with cols[5]:
                notes = st.text_input("Notes", value=ex.notes or "", key=f"notes_{i}", label_visibility="collapsed", placeholder="notes")

            edited_exercises.append(
                ExerciseEntry(
                    name=name,
                    sets=sets,
                    reps=reps,
                    weight=weight if weight > 0 else None,
                    unit=unit,
                    is_warmup=ex.is_warmup,
                    notes=notes if notes else None,
                    entry_type="planned",
                )
            )

    st.divider()
    if st.button("Save Workout Plan", type="primary"):
        session.planned_exercises = edited_exercises
        session.title = edited_title
        session_id = generator.save_session(session)
        st.success("Workout saved! Go to Log Workout when you're done.")
        st.session_state.generated_workout = None
        st.rerun()
