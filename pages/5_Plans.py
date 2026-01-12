import streamlit as st

from database.repositories import PlanRepository, ProfileRepository
from llm.client import generate_completion, generate_chat_completion
from llm.prompts import build_plan_chat_prompt, build_plan_modification_prompt, build_example_workouts_prompt, build_plan_extraction_prompt
from llm.parsers import parse_plan_data, parse_example_workouts
from models.domain import Plan, UserProfile

st.set_page_config(page_title="Plans - Fitness AI", page_icon="💪", layout="wide")

st.header("Training Plans")

plan_repo = PlanRepository()
profile_repo = ProfileRepository()

# Initialize session state
if "plan_chat_messages" not in st.session_state:
    st.session_state.plan_chat_messages = []
if "plan_creation_mode" not in st.session_state:
    st.session_state.plan_creation_mode = False
if "proposed_plan" not in st.session_state:
    st.session_state.proposed_plan = None
if "example_workouts" not in st.session_state:
    st.session_state.example_workouts = None
if "plan_modification_mode" not in st.session_state:
    st.session_state.plan_modification_mode = False
if "plan_to_modify" not in st.session_state:
    st.session_state.plan_to_modify = None


def start_plan_creation():
    st.session_state.plan_creation_mode = True
    st.session_state.plan_chat_messages = []
    st.session_state.proposed_plan = None
    st.session_state.example_workouts = None


def cancel_plan_creation():
    st.session_state.plan_creation_mode = False
    st.session_state.plan_chat_messages = []
    st.session_state.proposed_plan = None
    st.session_state.example_workouts = None


def save_plan():
    if st.session_state.proposed_plan:
        plan = Plan(
            name=st.session_state.proposed_plan["name"],
            description=st.session_state.proposed_plan["description"],
        )
        plan_repo.create(plan)
        st.session_state.plan_creation_mode = False
        st.session_state.plan_chat_messages = []
        st.session_state.proposed_plan = None
        st.session_state.example_workouts = None
        st.rerun()


def start_plan_modification(plan: Plan):
    st.session_state.plan_modification_mode = True
    st.session_state.plan_to_modify = plan
    st.session_state.plan_chat_messages = []
    st.session_state.proposed_plan = None
    st.session_state.example_workouts = None


def cancel_plan_modification():
    st.session_state.plan_modification_mode = False
    st.session_state.plan_to_modify = None
    st.session_state.plan_chat_messages = []
    st.session_state.proposed_plan = None
    st.session_state.example_workouts = None


def save_modified_plan():
    if st.session_state.proposed_plan and st.session_state.plan_to_modify:
        plan = Plan(
            id=st.session_state.plan_to_modify.id,
            name=st.session_state.proposed_plan["name"],
            description=st.session_state.proposed_plan["description"],
            is_active=st.session_state.plan_to_modify.is_active,
        )
        plan_repo.update(plan)
        cancel_plan_modification()
        st.rerun()


# Plan creation mode
if st.session_state.plan_creation_mode:
    st.subheader("Create New Plan")

    col1, col2 = st.columns([2, 1])

    with col1:
        # Chat interface
        st.markdown("**Chat with your coach to design a plan**")

        # Display chat history
        for msg in st.session_state.plan_chat_messages:
            if msg["role"] == "user":
                st.chat_message("user").write(msg["content"])
            else:
                st.chat_message("assistant").write(msg["content"])

        # Chat input
        user_input = st.chat_input("Describe what you want to achieve...")

        if user_input:
            # Add user message
            st.session_state.plan_chat_messages.append({"role": "user", "content": user_input})

            # Get profile for context
            profile = profile_repo.get() or UserProfile()

            # Generate coach response
            system, _ = build_plan_chat_prompt(profile, st.session_state.plan_chat_messages)

            with st.spinner("Coach is thinking..."):
                response = generate_chat_completion(
                    system,
                    st.session_state.plan_chat_messages,
                    max_tokens=1500,
                )

            # Add assistant response
            st.session_state.plan_chat_messages.append({"role": "assistant", "content": response})
            st.rerun()

    with col2:
        st.markdown("**Actions**")

        # Extract plan button (after some conversation)
        if len(st.session_state.plan_chat_messages) >= 4:
            if st.button("Extract Plan from Conversation", type="primary"):
                with st.spinner("Extracting plan details..."):
                    system, user_msg = build_plan_extraction_prompt(st.session_state.plan_chat_messages)
                    response = generate_completion(system, user_msg)
                    name, description = parse_plan_data(response)
                    st.session_state.proposed_plan = {"name": name, "description": description}
                st.rerun()

        if st.button("Cancel", type="secondary"):
            cancel_plan_creation()
            st.rerun()

        # Show proposed plan if extracted
        if st.session_state.proposed_plan:
            st.divider()
            st.markdown("**Proposed Plan**")
            st.markdown(f"**Name:** {st.session_state.proposed_plan['name']}")
            st.markdown("**Description:**")
            st.text_area(
                "description",
                value=st.session_state.proposed_plan["description"],
                height=200,
                disabled=True,
                label_visibility="collapsed",
            )

            # Generate examples button
            if st.button("Show Example Workouts"):
                profile = profile_repo.get() or UserProfile()
                with st.spinner("Generating 10 example workouts..."):
                    system, user_msg = build_example_workouts_prompt(
                        st.session_state.proposed_plan["name"],
                        st.session_state.proposed_plan["description"],
                        profile,
                    )
                    response = generate_completion(system, user_msg, max_tokens=4000)
                    st.session_state.example_workouts = parse_example_workouts(response)
                st.rerun()

            if st.button("Save Plan", type="primary"):
                save_plan()

    # Show example workouts below
    if st.session_state.example_workouts:
        st.divider()
        st.subheader("Example Workouts")
        st.info("These are examples of what workouts in this plan might look like. They won't be saved - you'll generate real workouts once the plan is created.")

        cols = st.columns(2)
        for i, workout in enumerate(st.session_state.example_workouts):
            with cols[i % 2]:
                with st.expander(f"**{workout['title']}**", expanded=(i < 2)):
                    for ex in workout.get("exercises", []):
                        st.write(f"- {ex}")

# Plan modification mode
elif st.session_state.plan_modification_mode:
    plan_to_modify = st.session_state.plan_to_modify
    st.subheader(f"Modify Plan: {plan_to_modify.name}")

    col1, col2 = st.columns([2, 1])

    with col1:
        # Chat interface
        st.markdown("**Chat with your coach to modify the plan**")

        # Show original plan for reference
        with st.expander("Original Plan", expanded=False):
            st.write(plan_to_modify.description or "No description")

        # Display chat history
        for msg in st.session_state.plan_chat_messages:
            if msg["role"] == "user":
                st.chat_message("user").write(msg["content"])
            else:
                st.chat_message("assistant").write(msg["content"])

        # Chat input
        user_input = st.chat_input("Describe what you want to change...")

        if user_input:
            # Add user message
            st.session_state.plan_chat_messages.append({"role": "user", "content": user_input})

            # Get profile for context
            profile = profile_repo.get() or UserProfile()

            # Generate coach response
            system, _ = build_plan_modification_prompt(profile, plan_to_modify, st.session_state.plan_chat_messages)

            with st.spinner("Coach is thinking..."):
                response = generate_chat_completion(
                    system,
                    st.session_state.plan_chat_messages,
                    max_tokens=1500,
                )

            # Add assistant response
            st.session_state.plan_chat_messages.append({"role": "assistant", "content": response})
            st.rerun()

    with col2:
        st.markdown("**Actions**")

        # Extract plan button (after some conversation)
        if len(st.session_state.plan_chat_messages) >= 4:
            if st.button("Extract Updated Plan", type="primary"):
                with st.spinner("Extracting plan details..."):
                    system, user_msg = build_plan_extraction_prompt(st.session_state.plan_chat_messages)
                    response = generate_completion(system, user_msg)
                    name, description = parse_plan_data(response)
                    st.session_state.proposed_plan = {"name": name, "description": description}
                st.rerun()

        if st.button("Cancel", type="secondary"):
            cancel_plan_modification()
            st.rerun()

        # Show proposed plan if extracted
        if st.session_state.proposed_plan:
            st.divider()
            st.markdown("**Updated Plan**")
            st.markdown(f"**Name:** {st.session_state.proposed_plan['name']}")
            st.markdown("**Description:**")
            st.text_area(
                "description",
                value=st.session_state.proposed_plan["description"],
                height=200,
                disabled=True,
                label_visibility="collapsed",
            )

            # Generate examples button
            if st.button("Show Example Workouts"):
                profile = profile_repo.get() or UserProfile()
                with st.spinner("Generating 10 example workouts..."):
                    system, user_msg = build_example_workouts_prompt(
                        st.session_state.proposed_plan["name"],
                        st.session_state.proposed_plan["description"],
                        profile,
                    )
                    response = generate_completion(system, user_msg, max_tokens=4000)
                    st.session_state.example_workouts = parse_example_workouts(response)
                st.rerun()

            if st.button("Save Changes", type="primary"):
                save_modified_plan()

    # Show example workouts below
    if st.session_state.example_workouts:
        st.divider()
        st.subheader("Example Workouts")
        st.info("These are examples of what workouts in this plan might look like.")

        cols = st.columns(2)
        for i, workout in enumerate(st.session_state.example_workouts):
            with cols[i % 2]:
                with st.expander(f"**{workout['title']}**", expanded=(i < 2)):
                    for ex in workout.get("exercises", []):
                        st.write(f"- {ex}")

# Normal mode - show existing plans
else:
    col1, col2 = st.columns([3, 1])
    with col2:
        if st.button("Create New Plan", type="primary"):
            start_plan_creation()
            st.rerun()

    # List existing plans
    plans = plan_repo.list_all()

    if not plans:
        st.info("No plans yet. Create your first plan to get started!")
    else:
        active_plans = [p for p in plans if p.is_active]
        archived_plans = [p for p in plans if not p.is_active]

        if active_plans:
            st.subheader("Active Plans")
            for plan in active_plans:
                with st.expander(f"**{plan.name}**", expanded=True):
                    st.write(plan.description or "No description")
                    col_a, col_b = st.columns(2)
                    with col_a:
                        if st.button("Modify", key=f"modify_{plan.id}"):
                            start_plan_modification(plan)
                            st.rerun()
                    with col_b:
                        if st.button("Archive", key=f"archive_{plan.id}"):
                            plan_repo.archive(plan.id)
                            st.rerun()

        if archived_plans:
            st.subheader("Archived Plans")
            for plan in archived_plans:
                with st.expander(f"~~{plan.name}~~"):
                    st.write(plan.description or "No description")
