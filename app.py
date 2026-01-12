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

st.markdown(
    """
Use the sidebar to navigate:
- **Generate Workout** - Get today's training plan
- **Log Workout** - Record what you did
- **History** - Browse past sessions
- **Profile** - Set your goals and equipment
- **Plans** - Create and manage training plans
"""
)

profile_repo = ProfileRepository()
session_repo = SessionRepository()
plan_repo = PlanRepository()

profile = profile_repo.get()
if not profile or not profile.equipment:
    st.warning("Set up your profile first to get personalized workouts.")

# Show today's workout status
today_session = session_repo.get_by_date(date.today())
if today_session:
    title_display = today_session.title or "Workout"
    plan_display = f" ({today_session.plan_name})" if today_session.plan_name else ""

    if today_session.status == "planned":
        st.info(f"You have a planned workout for today: **{title_display}**{plan_display}. Go to Log Workout when you're done!")
    elif today_session.status == "completed":
        st.success(f"Today's workout complete! **{title_display}**{plan_display}")
else:
    st.info("No workout planned for today. Generate one to get started!")

# Show active plans
st.divider()
st.subheader("Your Active Plans")

active_plans = plan_repo.list_active()
if active_plans:
    for plan in active_plans:
        with st.container():
            st.markdown(f"**{plan.name}**")
            if plan.description:
                st.caption(plan.description[:200] + "..." if len(plan.description) > 200 else plan.description)
else:
    st.info("No active plans. Create one on the Plans page!")
    st.page_link("pages/5_Plans.py", label="Go to Plans", icon="📋")
