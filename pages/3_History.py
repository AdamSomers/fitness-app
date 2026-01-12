import streamlit as st
from datetime import date, timedelta

from services.history import HistoryService
from database.repositories import ExerciseRepository, PlanRepository

st.set_page_config(page_title="History - Fitness AI", page_icon="💪")

st.header("Workout History")

history_service = HistoryService()
exercise_repo = ExerciseRepository()
plan_repo = PlanRepository()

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
                    weight_str = f" @ {ex.weight} {ex.unit}" if ex.weight else ""
                    st.write(f"- {ex.name}: {ex.sets}x{ex.reps}{weight_str}")
            elif planned:
                st.markdown("**Planned Exercises:**")
                for ex in planned:
                    weight_str = f" @ {ex.weight} {ex.unit}" if ex.weight else ""
                    st.write(f"- {ex.name}: {ex.sets}x{ex.reps}{weight_str}")

            if session.llm_reasoning:
                with st.expander("Trainer's reasoning"):
                    st.write(session.llm_reasoning)

st.divider()
st.subheader("Export Data")
st.markdown("Download all your workout data as CSV for analysis or backup.")

csv_data = history_service.export_csv()
st.download_button(
    "Download CSV",
    csv_data,
    "workout_history.csv",
    "text/csv",
    type="primary",
)
