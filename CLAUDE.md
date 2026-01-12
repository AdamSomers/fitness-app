# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the App

```bash
# Start the Streamlit app (runs on localhost:8501)
uv run streamlit run app.py

# Seed database with test data
uv run python seed.py          # Add sample data
uv run python seed.py --reset  # Clear DB and reseed
```

Requires `ANTHROPIC_API_KEY` in `.env` file.

## Architecture Overview

This is a Streamlit-based fitness training app that uses Claude API for personalized workout generation and freeform workout log parsing.

### Layer Structure

```
Pages (Streamlit UI)     →  Services (Business Logic)  →  Repositories (Data Access)
                         →  LLM Layer (Claude API)     →  Database (SQLite)
```

### Key Directories

- **`/pages/`** - Streamlit pages (numbered for sidebar ordering)
- **`/database/`** - SQLite connection, schema, repository classes
- **`/services/`** - Business logic (workout generation, logging, history)
- **`/llm/`** - Anthropic client wrapper, prompt builders, response parsers
- **`/models/`** - Domain dataclasses (ExerciseEntry, WorkoutSession, UserProfile, Plan)

### Data Flow

**Workout Generation:**
User selects plan → `WorkoutGenerator` builds prompt with profile + history → Claude generates exercises + reasoning → Parser extracts JSON → Saved as `WorkoutSession` with `status=planned`

**Workout Logging:**
User enters freeform text (e.g., "DL 3x5 @ 155") → `WorkoutLogger` sends to Claude with parsing prompt → Returns structured exercises → Saved as `entry_type=actual`

### Database Schema

- **user_profile** - Single row with goals, equipment, injuries, preferences
- **plans** - Training plans (name, description, is_active)
- **workout_sessions** - Workouts with plan_id, title, status, date
- **exercise_entries** - Exercises linked to sessions (planned vs actual)

### LLM Integration Pattern

All LLM calls include full context:
- User profile (goals, equipment, injuries)
- Recent workout history (last 10 completed)
- Current plan description
- Today's date

Prompts are built in `/llm/prompts.py`, responses parsed in `/llm/parsers.py`.

### Python 3.9 Compatibility

Use `Optional[int]` and `List[str]` from typing module instead of `int | None` or `list[str]` syntax.
