"""FastAPI backend for the Fitness AI app."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from database.connection import init_db
from api.routes import auth, profile, plans, workouts, history, dev

# Initialize database on startup
init_db()

app = FastAPI(title="Fitness AI", version="2.0.0")

# CORS for React dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register routers
app.include_router(auth.router, prefix="/api")
app.include_router(profile.router, prefix="/api")
app.include_router(plans.router, prefix="/api")
app.include_router(workouts.router, prefix="/api")
app.include_router(history.router, prefix="/api")
app.include_router(dev.router, prefix="/api")


@app.get("/api/health")
def health_check():
    return {"status": "ok"}
