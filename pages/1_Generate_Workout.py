import streamlit as st
from datetime import date

from database.repositories import ProfileRepository, SessionRepository, ExerciseRepository, PlanRepository
from services.workout_generator import WorkoutGenerator
from models.domain import ExerciseEntry

st.set_page_config(page_title="Generate Workout - Fitness AI", page_icon="💪")

st.header("Generate Workout")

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

# Check for active plans
plans = plan_repo.list_active()
if not plans:
    st.warning("Please create a plan first.")
    st.page_link("pages/5_Plans.py", label="Go to Plans", icon="📋")
    st.stop()

if "generated_workout" not in st.session_state:
    st.session_state.generated_workout = None
if "just_queued_plan" not in st.session_state:
    st.session_state.just_queued_plan = None

# Show success message if we just queued a workout
just_queued = False
if st.session_state.just_queued_plan:
    plan_name = st.session_state.just_queued_plan
    st.session_state.just_queued_plan = None
    st.success(f"Workout queued for **{plan_name}**!")
    st.page_link("pages/2_Log_Workout.py", label="Log your workout", icon="📝")
    just_queued = True

# Plan selection (required)
plan_options = {p.name: p for p in plans}
selected_plan_name = st.selectbox(
    "Select a plan",
    options=list(plan_options.keys()),
    help="Choose a training plan to generate a workout for",
)
selected_plan = plan_options[selected_plan_name]

# Show info if plan already has a queued workout (but not if we just queued one)
if selected_plan.queued_session_id and not just_queued:
    st.info(f"**{selected_plan_name}** already has a queued workout. Generating a new one will replace it.")

user_context = st.text_area(
    "Any context for today?",
    placeholder="e.g., 'Feeling tired', 'Want to focus on back', 'Only have 30 mins', 'Want to do a run'",
    help="Optional - add any notes that should influence today's workout",
)

if st.button("Generate Workout", type="primary"):
    with st.spinner("Generating your personalized workout..."):
        try:
            session = generator.generate(plan_id=selected_plan.id, user_context=user_context)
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

    st.caption(f"Plan: {selected_plan_name}")

    if session.llm_reasoning:
        with st.expander("Why this workout?", expanded=True):
            st.write(session.llm_reasoning)

    st.markdown("**Exercises** (edit if needed, one per line):")

    # Convert exercises to text for editing
    exercise_text = "\n".join(ex.text for ex in session.planned_exercises)
    edited_text = st.text_area(
        "Exercises",
        value=exercise_text,
        height=300,
        label_visibility="collapsed",
    )

    # Parse edited text back to exercises
    edited_exercises = [
        ExerciseEntry(text=line.strip(), entry_type="planned")
        for line in edited_text.split('\n')
        if line.strip()
    ]

    st.divider()

    # Action buttons
    col1, col2 = st.columns(2)
    with col1:
        if st.button("Queue for later", type="secondary"):
            session.planned_exercises = edited_exercises
            session.title = edited_title
            session_id = generator.save_session(session)
            plan_repo.queue_workout(selected_plan.id, session_id)
            st.session_state.just_queued_plan = selected_plan_name
            st.session_state.generated_workout = None
            st.rerun()

    with col2:
        if st.button("Log this workout", type="primary"):
            session.planned_exercises = edited_exercises
            session.title = edited_title
            session_id = generator.save_session(session)
            plan_repo.queue_workout(selected_plan.id, session_id)
            # Set session state to pre-fill log page
            st.session_state.log_plan_id = selected_plan.id
            st.session_state.generated_workout = None
            st.switch_page("pages/2_Log_Workout.py")
