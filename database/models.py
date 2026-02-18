"""SQLAlchemy ORM models."""
from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Text, Boolean, DateTime, Date, ForeignKey,
    CheckConstraint, Index, create_engine,
)
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    profile = relationship("UserProfileModel", back_populates="user", uselist=False)
    plans = relationship("PlanModel", back_populates="user")
    workout_sessions = relationship("WorkoutSessionModel", back_populates="user")
    rate_limits = relationship("RateLimitEntry", back_populates="user")


class UserProfileModel(Base):
    __tablename__ = "user_profile"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True)
    goals = Column(Text, default="")
    equipment = Column(Text, default="")
    injuries = Column(Text, default="")
    preferences = Column(Text, default="")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="profile")


class PlanModel(Base):
    __tablename__ = "plans"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, default="")
    is_active = Column(Boolean, default=True)
    queued_session_id = Column(Integer, ForeignKey("workout_sessions.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="plans")
    queued_session = relationship("WorkoutSessionModel", foreign_keys=[queued_session_id])

    __table_args__ = (
        Index("idx_plans_user_active", "user_id", "is_active"),
    )


class WorkoutSessionModel(Base):
    __tablename__ = "workout_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    plan_id = Column(Integer, ForeignKey("plans.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(255), nullable=True)
    date = Column(Date, nullable=False)
    status = Column(String(20), default="planned")
    notes = Column(Text, nullable=True)
    duration_minutes = Column(Integer, nullable=True)
    user_context = Column(Text, nullable=True)
    llm_reasoning = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="workout_sessions")
    plan = relationship("PlanModel", foreign_keys=[plan_id])
    exercises = relationship("ExerciseEntryModel", back_populates="session", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint("status IN ('planned', 'completed', 'skipped')", name="ck_session_status"),
        Index("idx_sessions_user_date", "user_id", "date"),
        Index("idx_sessions_status", "status"),
        Index("idx_sessions_plan", "plan_id"),
    )


class ExerciseEntryModel(Base):
    __tablename__ = "exercise_entries"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey("workout_sessions.id", ondelete="CASCADE"), nullable=False)
    entry_type = Column(String(20), default="actual")
    text = Column(Text, nullable=False)
    order_index = Column(Integer, default=0)

    session = relationship("WorkoutSessionModel", back_populates="exercises")

    __table_args__ = (
        CheckConstraint("entry_type IN ('planned', 'actual')", name="ck_entry_type"),
        Index("idx_entries_session", "session_id"),
    )


class RateLimitEntry(Base):
    __tablename__ = "rate_limits"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    endpoint = Column(String(255), nullable=False)
    hit_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="rate_limits")

    __table_args__ = (
        Index("idx_rate_limits_user_endpoint", "user_id", "endpoint", "hit_at"),
    )
