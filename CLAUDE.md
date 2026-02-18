# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Running the App

```bash
# Backend (FastAPI on localhost:8000)
uv run uvicorn api.main:app --reload --port 8000

# Frontend (React/Vite on localhost:5173, proxied to backend)
cd frontend && npm run dev

# Or with Docker Compose
docker compose up

# Legacy: Start the Streamlit app (runs on localhost:8501)
uv run streamlit run app.py

# Seed database with test data
uv run python seed.py          # Add sample data
uv run python seed.py --reset  # Clear DB and reseed
```

Requires `ANTHROPIC_API_KEY` in `.env` file.

## Architecture Overview

React + FastAPI fitness training app that uses Claude API for personalized workout generation and freeform workout log parsing.

### Layer Structure

```
Frontend (React/Vite)  →  API (FastAPI REST)  →  Services (Business Logic)  →  Repositories (Data Access)
                                              →  LLM Layer (Claude API)     →  Database (SQLite)
```

### Key Directories

- **`/frontend/`** - React + Vite + Tailwind CSS frontend
- **`/frontend/src/pages/`** - Page components (Home, Generate, Log, History, Profile, Plans, DevTools)
- **`/frontend/src/api.js`** - API client functions
- **`/api/`** - FastAPI application and route handlers
- **`/api/routes/`** - REST endpoint modules (profile, plans, workouts, history, dev)
- **`/api/schemas.py`** - Pydantic request/response models
- **`/database/`** - SQLite connection, schema, repository classes
- **`/services/`** - Business logic (workout generation, logging, history)
- **`/llm/`** - Anthropic client wrapper, prompt builders, response parsers
- **`/models/`** - Domain dataclasses (ExerciseEntry, WorkoutSession, UserProfile, Plan)
- **`/pages/`** - Legacy Streamlit pages (still functional)

### Data Flow

**Workout Generation:**
User selects plan → `WorkoutGenerator` builds prompt with profile + history → Claude generates exercises + reasoning → Parser extracts structured data → Saved as `WorkoutSession` with `status=planned`

**Workout Logging:**
User enters freeform text (e.g., "DL 3x5 @ 155") → `WorkoutLogger` sends to Claude with parsing prompt → Returns structured exercises → Saved as `entry_type=actual`

### Database Schema

- **user_profile** - Single row with goals, equipment, injuries, preferences
- **plans** - Training plans (name, description, is_active)
- **workout_sessions** - Workouts with plan_id, title, status, date
- **exercise_entries** - Exercises linked to sessions (planned vs actual)

### API Endpoints

- `GET/PUT /api/profile` — user profile
- `GET/POST/PUT/DELETE /api/plans` — training plans CRUD
- `POST /api/plans/chat` — plan creation/modification chat with LLM
- `POST /api/plans/extract` — extract plan from chat conversation
- `POST /api/plans/examples` — generate example workouts for a plan
- `POST /api/workouts/generate` — generate workout via Claude
- `POST /api/workouts/queue` — save and queue generated workout
- `POST /api/workouts/parse` — parse freeform workout log via Claude
- `POST /api/workouts/{id}/complete` — complete a planned workout
- `POST /api/workouts/adhoc` — create ad-hoc completed workout
- `POST /api/workouts/feedback` — get coach feedback on workout
- `GET /api/history` — workout history with filters
- `POST /api/dev/export`, `POST /api/dev/import` — data export/import
- `POST /api/dev/simulate` — plan rollout simulation

### LLM Integration Pattern

All LLM calls include full context:
- User profile (goals, equipment, injuries)
- Recent workout history (last 10 completed)
- Current plan description
- Today's date

Prompts are built in `/llm/prompts.py`, responses parsed in `/llm/parsers.py`.

### Python 3.9 Compatibility

Use `Optional[int]` and `List[str]` from typing module instead of `int | None` or `list[str]` syntax.
