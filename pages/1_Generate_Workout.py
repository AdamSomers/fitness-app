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

# Track if user wants to generate despite existing workout
if "force_generate" not in st.session_state:
    st.session_state.force_generate = False

# Check for existing workout today
existing = session_repo.get_by_date(date.today())
if existing and not st.session_state.force_generate:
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
            st.write(f"- {ex.text}")

        if st.button("Generate New Workout", type="secondary"):
            st.session_state.force_generate = True
            if "generated_workout" in st.session_state:
                del st.session_state["generated_workout"]
            st.rerun()
        st.stop()

    elif existing.status == "completed":
        st.success("You've already completed today's workout!")
        if st.button("Generate Another Workout"):
            st.session_state.force_generate = True
            st.rerun()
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
    placeholder="e.g., 'Feeling tired', 'Want to focus on back', 'Only have 30 mins', 'Want to do a run'",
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
    if st.button("Save Workout Plan", type="primary"):
        session.planned_exercises = edited_exercises
        session.title = edited_title
        session_id = generator.save_session(session)
        st.success("Workout saved! Go to Log Workout when you're done.")
        st.session_state.generated_workout = None
        st.session_state.force_generate = False
        st.rerun()
