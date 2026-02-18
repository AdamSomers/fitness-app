# Fitness App Rewrite: Streamlit → React + FastAPI

## Goal
Reimplement this Streamlit fitness app as a React (Vite) frontend + FastAPI backend, keeping the same functionality.

## Architecture

### Backend (FastAPI)
- `/api/` directory
- FastAPI app with CORS enabled
- REST endpoints mirroring existing services:
  - `GET/PUT /api/profile` — user profile
  - `GET/POST/PUT/DELETE /api/plans` — training plans
  - `POST /api/workouts/generate` — generate workout via Claude
  - `GET/POST/PUT /api/workouts` — workout CRUD
  - `POST /api/workouts/{id}/log` — parse freeform log via Claude
  - `GET /api/history` — workout history with filters
  - `POST /api/dev/export`, `POST /api/dev/import` — data export/import
  - `POST /api/dev/simulate` — plan rollout simulation
- Reuse existing: database/, services/, llm/, models/ — adapt as needed
- SQLite stays, same schema
- Load ANTHROPIC_API_KEY from .env

### Frontend (React + Vite)
- `/frontend/` directory
- React 18+ with React Router
- Tailwind CSS for styling — clean, modern, serviceable
- Pages matching existing Streamlit pages:
  - Generate Workout
  - Log Workout
  - History
  - Profile
  - Plans
  - Dev Tools
- Sidebar navigation
- Responsive layout

### Running locally
- Backend: `uvicorn api.main:app --reload --port 8000`
- Frontend: `cd frontend && npm run dev` (port 5173, proxied to backend)
- Or Docker Compose for both

### Key constraints
- Keep all LLM prompts and parsing logic identical
- Keep the SQLite schema identical so existing data works
- Python 3.9+ compatible
- The app should be fully functional when done — not a skeleton

## What NOT to change
- LLM prompt content and structure
- Database schema
- Domain models (can convert to Pydantic for API layer)
- Workout parsing logic

## Steps
1. Create FastAPI backend with all endpoints
2. Verify backend works with existing DB + tests
3. Create React frontend with all pages
4. Wire frontend to backend
5. Test end-to-end
6. Add Docker Compose
7. Update README

Do it all. Full implementation. Commit when done.
