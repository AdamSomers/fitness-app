import streamlit as st
from datetime import date

from database.connection import init_db
from database.repositories import ProfileRepository, SessionRepository, PlanRepository

init_db()

st.set_page_config(
    page_title="Fitness AI",
    page_icon="💪",
    layout="wide",
)

st.title("Fitness AI Trainer")

profile_repo = ProfileRepository()
session_repo = SessionRepository()
plan_repo = PlanRepository()

profile = profile_repo.get()
active_plans = plan_repo.list_active()
has_profile = profile and (profile.goals or profile.equipment)
has_plans = len(active_plans) > 0

# Show getting started guide for new users
if not has_profile or not has_plans:
    st.header("Getting Started")
    st.markdown("Follow these steps to get personalized AI-powered workouts:")

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        if has_profile:
            st.success("**Step 1: Profile**")
            st.caption("Your goals and equipment are set up.")
        else:
            st.error("**Step 1: Profile**")
            st.caption("Tell us your goals, equipment, and any limitations.")
            st.page_link("pages/4_Profile.py", label="Create Profile", icon="👤")

    with col2:
        if has_plans:
            st.success("**Step 2: Plan**")
            st.caption("You have an active training plan.")
        elif has_profile:
            st.error("**Step 2: Plan**")
            st.caption("Create a training plan to guide your workouts.")
            st.page_link("pages/5_Plans.py", label="Create Plan", icon="📋")
        else:
            st.info("**Step 2: Plan**")
            st.caption("Create a training plan to guide your workouts.")

    with col3:
        if has_profile and has_plans:
            st.info("**Step 3: Generate**")
            st.caption("Generate personalized workouts based on your plan.")
            st.page_link("pages/1_Generate_Workout.py", label="Generate Workout", icon="⚡")
        else:
            st.info("**Step 3: Generate**")
            st.caption("Generate personalized workouts based on your plan.")

    with col4:
        st.info("**Step 4: Log**")
        st.caption("Record what you did and track your progress.")

    st.divider()

# Show today's workout status
st.header("Today's Status")
today_session = session_repo.get_by_date(date.today())
if today_session:
    title_display = today_session.title or "Workout"
    plan_display = f" ({today_session.plan_name})" if today_session.plan_name else ""

    if today_session.status == "planned":
        st.info(f"You have a planned workout: **{title_display}**{plan_display}")
        st.page_link("pages/2_Log_Workout.py", label="Log Workout", icon="📝")
    elif today_session.status == "completed":
        st.success(f"Workout complete: **{title_display}**{plan_display}")
        st.page_link("pages/3_History.py", label="View History", icon="📊")
else:
    if has_profile and has_plans:
        st.info("No workout planned for today.")
        st.page_link("pages/1_Generate_Workout.py", label="Generate Workout", icon="⚡")
    else:
        st.info("Complete the setup steps above to generate your first workout.")

# Show active plans
st.divider()
st.header("Your Training Plans")

if active_plans:
    for plan in active_plans:
        with st.container():
            st.subheader(plan.name)
            if plan.description:
                st.caption(plan.description[:200] + "..." if len(plan.description) > 200 else plan.description)
    st.page_link("pages/5_Plans.py", label="Manage Plans", icon="📋")
else:
    if has_profile:
        st.warning("You don't have any training plans yet.")
        st.markdown("A training plan helps the AI generate appropriate workouts for your goals.")
        st.page_link("pages/5_Plans.py", label="Create Your First Plan", icon="📋")
    else:
        st.info("Create your profile first, then set up a training plan.")
