# Multi-User + Deployment Upgrade

Build on top of the existing React + FastAPI rewrite. This branch adds multi-user support, auth, Postgres, rate limiting, and deployment config.

## 1. Authentication
- Email/password auth with JWT tokens
- Endpoints: POST /api/auth/register, POST /api/auth/login, POST /api/auth/refresh
- Passwords hashed with bcrypt
- JWT access tokens (short-lived, 15min) + refresh tokens (7 days)
- Protected routes require Authorization: Bearer <token>
- Frontend: login/register pages, token stored in localStorage, axios interceptor for auth header + refresh

## 2. Multi-Tenancy
- Add `user_id` column to: user_profile, plans, workout_sessions
- exercise_entries already scoped through workout_sessions
- All queries filtered by authenticated user's ID
- Users can only see/modify their own data

## 3. Database: SQLite → PostgreSQL
- Use SQLAlchemy (async with asyncpg) or keep raw SQL with asyncpg
- Migrate the existing schema, adding user_id columns + users table
- Users table: id, email, password_hash, created_at
- Keep a SQLite fallback mode for local dev if easy, otherwise Postgres-only is fine
- Add alembic for migrations

## 4. Rate Limiting
- Per-user limits on LLM-hitting endpoints:
  - /api/workouts/generate — 20/day per user
  - /api/workouts/{id}/log — 50/day per user  
  - /api/dev/simulate — 5/day per user
- Return 429 with clear error message when exceeded
- Simple in-DB tracking (no Redis needed for this scale)
- Frontend should show the error gracefully

## 5. Deployment Config (Fly.io)
- fly.toml for the backend
- Frontend built as static files, served by backend (or separate Fly app)
- Fly Postgres for DB
- Environment variables: DATABASE_URL, ANTHROPIC_API_KEY, JWT_SECRET
- Dockerfile updated for production build

## 6. Docker Compose Update
- Add postgres service
- Backend depends on postgres
- Volume for postgres data
- Environment variables

## Constraints
- Don't break existing functionality
- Keep the UI clean — add login/register pages that match the existing Tailwind style
- Commit with clear messages when each major piece is done

## Order of Operations
1. Add Postgres + SQLAlchemy + users table + migrations
2. Add auth endpoints + JWT middleware
3. Add user_id to all data tables, scope all queries
4. Add rate limiting
5. Update frontend with auth flow
6. Update Docker Compose
7. Add Fly.io config
8. Test everything end-to-end
