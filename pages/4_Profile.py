import streamlit as st

from database.repositories import ProfileRepository
from models.domain import UserProfile

st.set_page_config(page_title="Profile - Fitness AI", page_icon="💪")

st.header("Your Profile")
st.markdown("This information is sent to the AI with every request to personalize your workouts.")

profile_repo = ProfileRepository()
profile = profile_repo.get() or UserProfile()

goals = st.text_area(
    "Goals",
    value=profile.goals,
    placeholder="e.g., Build strength, lose fat, improve mobility, recomp during paternity leave",
    height=100,
)

equipment = st.text_area(
    "Available Equipment",
    value=profile.equipment,
    placeholder="e.g., Squat rack, flat bench, adjustable dumbbells (up to 50 lbs), pull-up bar",
    height=100,
)

injuries = st.text_area(
    "Injuries / Limitations",
    value=profile.injuries,
    placeholder="e.g., Lower back sensitivity - avoid heavy deadlifts without warmup, no overhead pressing",
    height=100,
)

preferences = st.text_area(
    "Preferences",
    value=profile.preferences,
    placeholder="e.g., Prefer compound movements, like supersets, morning workouts, A/B/C split",
    height=100,
)

if st.button("Save Profile", type="primary"):
    profile_repo.upsert(
        UserProfile(
            goals=goals,
            equipment=equipment,
            injuries=injuries,
            preferences=preferences,
        )
    )
    st.success("Profile saved!")
