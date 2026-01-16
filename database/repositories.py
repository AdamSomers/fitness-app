from datetime import date, datetime
from typing import Optional, List
import sqlite3

from .connection import get_connection, init_db
from models.domain import UserProfile, WorkoutSession, ExerciseEntry, Plan

# Ensure database exists on first import
init_db()


class ProfileRepository:
    def get(self) -> Optional[UserProfile]:
        conn = get_connection()
        row = conn.execute("SELECT * FROM user_profile WHERE id = 1").fetchone()
        conn.close()
        if row is None:
            return None
        return UserProfile(
            goals=row["goals"] or "",
            equipment=row["equipment"] or "",
            injuries=row["injuries"] or "",
            preferences=row["preferences"] or "",
        )

    def upsert(self, profile: UserProfile) -> None:
        conn = get_connection()
        conn.execute(
            """
            INSERT INTO user_profile (id, goals, equipment, injuries, preferences, updated_at)
            VALUES (1, ?, ?, ?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(id) DO UPDATE SET
                goals = excluded.goals,
                equipment = excluded.equipment,
                injuries = excluded.injuries,
                preferences = excluded.preferences,
                updated_at = CURRENT_TIMESTAMP
            """,
            (profile.goals, profile.equipment, profile.injuries, profile.preferences),
        )
        conn.commit()
        conn.close()


class PlanRepository:
    def create(self, plan: Plan) -> int:
        conn = get_connection()
        cursor = conn.execute(
            "INSERT INTO plans (name, description, is_active) VALUES (?, ?, ?)",
            (plan.name, plan.description, plan.is_active),
        )
        plan_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return plan_id

    def get_by_id(self, plan_id: int) -> Optional[Plan]:
        conn = get_connection()
        row = conn.execute("SELECT * FROM plans WHERE id = ?", (plan_id,)).fetchone()
        conn.close()
        if row is None:
            return None
        return self._row_to_plan(row)

    def list_active(self) -> List[Plan]:
        conn = get_connection()
        rows = conn.execute(
            "SELECT * FROM plans WHERE is_active = 1 ORDER BY created_at DESC"
        ).fetchall()
        conn.close()
        return [self._row_to_plan(row) for row in rows]

    def list_all(self) -> List[Plan]:
        conn = get_connection()
        rows = conn.execute(
            "SELECT * FROM plans ORDER BY is_active DESC, created_at DESC"
        ).fetchall()
        conn.close()
        return [self._row_to_plan(row) for row in rows]

    def update(self, plan: Plan) -> None:
        conn = get_connection()
        conn.execute(
            "UPDATE plans SET name = ?, description = ?, is_active = ? WHERE id = ?",
            (plan.name, plan.description, plan.is_active, plan.id),
        )
        conn.commit()
        conn.close()

    def archive(self, plan_id: int) -> None:
        conn = get_connection()
        conn.execute("UPDATE plans SET is_active = 0 WHERE id = ?", (plan_id,))
        conn.commit()
        conn.close()

    def get_by_name(self, name: str) -> Optional[Plan]:
        """Find a plan by exact name match."""
        conn = get_connection()
        row = conn.execute(
            "SELECT * FROM plans WHERE name = ?", (name,)
        ).fetchone()
        conn.close()
        if row is None:
            return None
        return self._row_to_plan(row)

    def queue_workout(self, plan_id: int, session_id: int) -> None:
        """Set the queued workout for a plan. Deletes any existing queued workout."""
        conn = get_connection()
        # Get existing queued session to delete it
        row = conn.execute(
            "SELECT queued_session_id FROM plans WHERE id = ?", (plan_id,)
        ).fetchone()
        old_session_id = row["queued_session_id"] if row else None

        # Update the queue pointer
        conn.execute(
            "UPDATE plans SET queued_session_id = ? WHERE id = ?",
            (session_id, plan_id),
        )

        # Delete old queued session if it exists (exercises cascade delete)
        if old_session_id:
            conn.execute("DELETE FROM workout_sessions WHERE id = ?", (old_session_id,))

        conn.commit()
        conn.close()

    def clear_queue(self, plan_id: int) -> None:
        """Clear the queued workout for a plan."""
        conn = get_connection()
        conn.execute(
            "UPDATE plans SET queued_session_id = NULL WHERE id = ?",
            (plan_id,),
        )
        conn.commit()
        conn.close()

    def get_queued_session(self, plan_id: int) -> Optional[WorkoutSession]:
        """Get the queued workout session for a plan."""
        conn = get_connection()
        row = conn.execute(
            """
            SELECT ws.*, p.name as plan_name
            FROM plans pl
            JOIN workout_sessions ws ON pl.queued_session_id = ws.id
            LEFT JOIN plans p ON ws.plan_id = p.id
            WHERE pl.id = ?
            """,
            (plan_id,),
        ).fetchone()
        conn.close()
        if row is None:
            return None
        return self._row_to_session(row)

    def _row_to_session(self, row: sqlite3.Row) -> WorkoutSession:
        """Convert a row to WorkoutSession (used by get_queued_session)."""
        created_at = None
        if row["created_at"]:
            created_at = datetime.fromisoformat(row["created_at"])
        completed_at = None
        if row["completed_at"]:
            completed_at = datetime.fromisoformat(row["completed_at"])
        return WorkoutSession(
            id=row["id"],
            plan_id=row["plan_id"],
            title=row["title"],
            date=date.fromisoformat(row["date"]),
            status=row["status"],
            notes=row["notes"],
            duration_minutes=row["duration_minutes"],
            user_context=row["user_context"],
            llm_reasoning=row["llm_reasoning"],
            created_at=created_at,
            completed_at=completed_at,
            plan_name=row["plan_name"] if "plan_name" in row.keys() else None,
        )

    def _row_to_plan(self, row: sqlite3.Row) -> Plan:
        created_at = None
        if row["created_at"]:
            created_at = datetime.fromisoformat(row["created_at"])
        return Plan(
            id=row["id"],
            name=row["name"],
            description=row["description"] or "",
            is_active=bool(row["is_active"]),
            queued_session_id=row["queued_session_id"],
            created_at=created_at,
        )


class SessionRepository:
    def create(self, session: WorkoutSession) -> int:
        conn = get_connection()
        cursor = conn.execute(
            """
            INSERT INTO workout_sessions
            (plan_id, title, date, status, notes, duration_minutes, user_context, llm_reasoning)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                session.plan_id,
                session.title,
                session.date.isoformat(),
                session.status,
                session.notes,
                session.duration_minutes,
                session.user_context,
                session.llm_reasoning,
            ),
        )
        session_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return session_id

    def get_by_id(self, session_id: int) -> Optional[WorkoutSession]:
        conn = get_connection()
        row = conn.execute(
            """
            SELECT ws.*, p.name as plan_name
            FROM workout_sessions ws
            LEFT JOIN plans p ON ws.plan_id = p.id
            WHERE ws.id = ?
            """,
            (session_id,),
        ).fetchone()
        conn.close()
        if row is None:
            return None
        return self._row_to_session(row)

    def get_by_date(self, target_date: date) -> Optional[WorkoutSession]:
        conn = get_connection()
        row = conn.execute(
            """
            SELECT ws.*, p.name as plan_name
            FROM workout_sessions ws
            LEFT JOIN plans p ON ws.plan_id = p.id
            WHERE ws.date = ?
            ORDER BY ws.created_at DESC LIMIT 1
            """,
            (target_date.isoformat(),),
        ).fetchone()
        conn.close()
        if row is None:
            return None
        return self._row_to_session(row)

    def get_latest_planned(self) -> Optional[WorkoutSession]:
        conn = get_connection()
        row = conn.execute(
            """
            SELECT ws.*, p.name as plan_name
            FROM workout_sessions ws
            LEFT JOIN plans p ON ws.plan_id = p.id
            WHERE ws.status = 'planned'
            ORDER BY ws.date DESC, ws.created_at DESC LIMIT 1
            """
        ).fetchone()
        conn.close()
        if row is None:
            return None
        return self._row_to_session(row)

    def list_recent(self, limit: int = 30, plan_id: Optional[int] = None) -> List[WorkoutSession]:
        conn = get_connection()
        if plan_id:
            rows = conn.execute(
                """
                SELECT ws.*, p.name as plan_name
                FROM workout_sessions ws
                LEFT JOIN plans p ON ws.plan_id = p.id
                WHERE ws.plan_id = ?
                ORDER BY ws.date DESC, ws.created_at DESC LIMIT ?
                """,
                (plan_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT ws.*, p.name as plan_name
                FROM workout_sessions ws
                LEFT JOIN plans p ON ws.plan_id = p.id
                ORDER BY ws.date DESC, ws.created_at DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        conn.close()
        return [self._row_to_session(row) for row in rows]

    def list_by_date_range(
        self,
        start_date: Optional[date] = None,
        end_date: Optional[date] = None,
        status: Optional[str] = None,
        plan_id: Optional[int] = None,
        limit: int = 50,
    ) -> List[WorkoutSession]:
        """List sessions with filters applied in SQL before the limit."""
        conn = get_connection()

        conditions = []
        params = []

        if start_date:
            conditions.append("ws.date >= ?")
            params.append(start_date.isoformat())
        if end_date:
            conditions.append("ws.date <= ?")
            params.append(end_date.isoformat())
        if status:
            conditions.append("ws.status = ?")
            params.append(status)
        if plan_id is not None:
            conditions.append("ws.plan_id = ?")
            params.append(plan_id)

        where_clause = ""
        if conditions:
            where_clause = "WHERE " + " AND ".join(conditions)

        params.append(limit)

        rows = conn.execute(
            f"""
            SELECT ws.*, p.name as plan_name
            FROM workout_sessions ws
            LEFT JOIN plans p ON ws.plan_id = p.id
            {where_clause}
            ORDER BY ws.date DESC, ws.created_at DESC
            LIMIT ?
            """,
            params,
        ).fetchall()
        conn.close()
        return [self._row_to_session(row) for row in rows]

    def list_completed(self, limit: int = 10, plan_id: Optional[int] = None) -> List[WorkoutSession]:
        conn = get_connection()
        if plan_id:
            rows = conn.execute(
                """
                SELECT ws.*, p.name as plan_name
                FROM workout_sessions ws
                LEFT JOIN plans p ON ws.plan_id = p.id
                WHERE ws.status = 'completed' AND ws.plan_id = ?
                ORDER BY ws.date DESC LIMIT ?
                """,
                (plan_id, limit),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT ws.*, p.name as plan_name
                FROM workout_sessions ws
                LEFT JOIN plans p ON ws.plan_id = p.id
                WHERE ws.status = 'completed'
                ORDER BY ws.date DESC LIMIT ?
                """,
                (limit,),
            ).fetchall()
        conn.close()
        return [self._row_to_session(row) for row in rows]

    def update_status(
        self, session_id: int, status: str, completed_at: Optional[datetime] = None
    ) -> None:
        conn = get_connection()
        conn.execute(
            "UPDATE workout_sessions SET status = ?, completed_at = ? WHERE id = ?",
            (status, completed_at, session_id),
        )
        conn.commit()
        conn.close()

    def update(self, session: WorkoutSession) -> None:
        conn = get_connection()
        conn.execute(
            """
            UPDATE workout_sessions SET
                plan_id = ?,
                title = ?,
                status = ?,
                notes = ?,
                duration_minutes = ?,
                user_context = ?,
                llm_reasoning = ?,
                completed_at = ?
            WHERE id = ?
            """,
            (
                session.plan_id,
                session.title,
                session.status,
                session.notes,
                session.duration_minutes,
                session.user_context,
                session.llm_reasoning,
                session.completed_at,
                session.id,
            ),
        )
        conn.commit()
        conn.close()

    def get_by_date_and_title(
        self, target_date: date, title: str
    ) -> Optional[WorkoutSession]:
        """Find a session by date and title for conflict detection."""
        conn = get_connection()
        row = conn.execute(
            """
            SELECT ws.*, p.name as plan_name
            FROM workout_sessions ws
            LEFT JOIN plans p ON ws.plan_id = p.id
            WHERE ws.date = ? AND ws.title = ?
            LIMIT 1
            """,
            (target_date.isoformat(), title),
        ).fetchone()
        conn.close()
        if row is None:
            return None
        return self._row_to_session(row)

    def delete(self, session_id: int) -> None:
        """Delete a session (exercises cascade automatically)."""
        conn = get_connection()
        conn.execute("DELETE FROM workout_sessions WHERE id = ?", (session_id,))
        conn.commit()
        conn.close()

    def get_history_for_llm(self, limit: int = 10, plan_id: Optional[int] = None) -> str:
        sessions = self.list_completed(limit, plan_id)
        if not sessions:
            return "No previous workouts recorded."

        exercise_repo = ExerciseRepository()
        lines = []
        for session in sessions:
            exercises = exercise_repo.get_by_session(session.id, entry_type="actual")
            if not exercises:
                exercises = exercise_repo.get_by_session(session.id, entry_type="planned")

            title_str = session.title or "Workout"
            lines.append(f"## {session.date} - {title_str}")
            if session.notes:
                lines.append(f"Notes: {session.notes}")
            for ex in exercises:
                lines.append(f"- {ex.text}")
            lines.append("")

        return "\n".join(lines)

    def _row_to_session(self, row: sqlite3.Row) -> WorkoutSession:
        completed_at = None
        if row["completed_at"]:
            completed_at = datetime.fromisoformat(row["completed_at"])
        created_at = None
        if row["created_at"]:
            created_at = datetime.fromisoformat(row["created_at"])

        # Handle plan_name which may or may not be in the row
        plan_name = None
        try:
            plan_name = row["plan_name"]
        except (IndexError, KeyError):
            pass

        return WorkoutSession(
            id=row["id"],
            plan_id=row["plan_id"],
            title=row["title"],
            date=date.fromisoformat(row["date"]),
            status=row["status"],
            notes=row["notes"],
            duration_minutes=row["duration_minutes"],
            user_context=row["user_context"],
            llm_reasoning=row["llm_reasoning"],
            created_at=created_at,
            completed_at=completed_at,
            plan_name=plan_name,
        )


class ExerciseRepository:
    def bulk_create(
        self, session_id: int, entries: List[ExerciseEntry], entry_type: str = "actual"
    ) -> None:
        conn = get_connection()
        for i, entry in enumerate(entries):
            conn.execute(
                """
                INSERT INTO exercise_entries (session_id, entry_type, text, order_index)
                VALUES (?, ?, ?, ?)
                """,
                (session_id, entry_type, entry.text, i),
            )
        conn.commit()
        conn.close()

    def get_by_session(
        self, session_id: int, entry_type: Optional[str] = None
    ) -> List[ExerciseEntry]:
        conn = get_connection()
        if entry_type:
            rows = conn.execute(
                "SELECT * FROM exercise_entries WHERE session_id = ? AND entry_type = ? ORDER BY order_index",
                (session_id, entry_type),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM exercise_entries WHERE session_id = ? ORDER BY order_index",
                (session_id,),
            ).fetchall()
        conn.close()
        return [self._row_to_entry(row) for row in rows]

    def delete_by_session_and_type(self, session_id: int, entry_type: str) -> None:
        conn = get_connection()
        conn.execute(
            "DELETE FROM exercise_entries WHERE session_id = ? AND entry_type = ?",
            (session_id, entry_type),
        )
        conn.commit()
        conn.close()

    def export_all_csv(self) -> str:
        conn = get_connection()
        rows = conn.execute(
            """
            SELECT
                ws.date, p.name as plan_name, ws.title, ws.status, ws.notes as session_notes,
                ws.duration_minutes,
                ee.entry_type, ee.text, ee.order_index
            FROM workout_sessions ws
            LEFT JOIN plans p ON ws.plan_id = p.id
            JOIN exercise_entries ee ON ws.id = ee.session_id
            ORDER BY ws.date DESC, ee.order_index
            """
        ).fetchall()
        conn.close()

        lines = ["date,plan,title,status,session_notes,duration_minutes,entry_type,exercise"]
        for row in rows:
            # Escape commas in the exercise text
            exercise_text = (row["text"] or "").replace(",", ";")
            values = [
                str(row["date"]),
                (row["plan_name"] or "").replace(",", ";"),
                (row["title"] or "").replace(",", ";"),
                row["status"] or "",
                (row["session_notes"] or "").replace(",", ";"),
                str(row["duration_minutes"] or ""),
                row["entry_type"] or "",
                exercise_text,
            ]
            lines.append(",".join(values))

        return "\n".join(lines)

    def _row_to_entry(self, row: sqlite3.Row) -> ExerciseEntry:
        return ExerciseEntry(
            id=row["id"],
            text=row["text"],
            order_index=row["order_index"] or 0,
            entry_type=row["entry_type"] or "actual",
        )
