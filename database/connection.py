"""Database connection management using SQLAlchemy."""
import os
from pathlib import Path

from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker, Session

from .models import Base

# Determine database URL: use DATABASE_URL env var (Postgres) or fall back to SQLite
_database_url = os.environ.get("DATABASE_URL", "")

if _database_url:
    # Handle Heroku/Fly-style postgres:// -> postgresql://
    if _database_url.startswith("postgres://"):
        _database_url = _database_url.replace("postgres://", "postgresql://", 1)
    engine = create_engine(_database_url, pool_pre_ping=True)
else:
    # SQLite fallback for local dev
    db_path = Path(__file__).parent.parent / "data" / "fitness.db"
    db_path.parent.mkdir(exist_ok=True)
    engine = create_engine(
        f"sqlite:///{db_path}",
        connect_args={"check_same_thread": False},
    )
    # Enable foreign keys for SQLite
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()


SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Session:
    """Get a database session. Use as a context manager or call .close() manually."""
    return SessionLocal()


def init_db() -> None:
    """Create all tables if they don't exist."""
    Base.metadata.create_all(bind=engine)
