"""Persistent audit logging and incident activity history module."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional

from database.db_manager import DatabaseManager
from utils.date_utils import now_utc_str


class AuditHistoryService:
    """Records and queries all incident lifecycle and configuration audit events."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def log_action(
        self,
        incident_id: Optional[int],
        incident_code: str,
        action: str,
        field_name: Optional[str] = None,
        previous_value: Optional[Any] = None,
        new_value: Optional[Any] = None,
        details: Optional[str] = None,
        performed_by: str = "System",
        created_at: Optional[str] = None,
        conn: Optional[sqlite3.Connection] = None,
    ) -> None:
        """Persist an audit history row inside an existing connection or a new transaction."""
        ts = created_at or now_utc_str()
        prev_str = None if previous_value is None else str(previous_value)
        new_str = None if new_value is None else str(new_value)

        sql = """
            INSERT INTO incident_history (
                incident_id, incident_code, action, field_name,
                previous_value, new_value, details, performed_by, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params = (
            incident_id,
            incident_code,
            action,
            field_name,
            prev_str,
            new_str,
            details,
            performed_by or "System",
            ts,
        )

        if conn is not None:
            conn.execute(sql, params)
        else:
            with self.db.transaction() as tx_conn:
                tx_conn.execute(sql, params)

    def get_history(
        self,
        incident_id: Optional[int] = None,
        incident_code: Optional[str] = None,
        action: Optional[str] = None,
        search: Optional[str] = None,
        limit: int = 500,
    ) -> List[Dict[str, Any]]:
        """Query audit history with optional filters."""
        clauses: List[str] = []
        params: List[Any] = []

        if incident_id is not None:
            clauses.append("incident_id = ?")
            params.append(incident_id)
        if incident_code:
            clauses.append("incident_code = ?")
            params.append(incident_code.strip())
        if action and action != "All":
            clauses.append("action = ?")
            params.append(action)
        if search and search.strip():
            like = f"%{search.strip()}%"
            clauses.append(
                "(incident_code LIKE ? OR details LIKE ? OR performed_by LIKE ? OR action LIKE ?)"
            )
            params.extend([like, like, like, like])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT id, incident_id, incident_code, action, field_name,
                   previous_value, new_value, details, performed_by, created_at
            FROM incident_history
            {where_sql}
            ORDER BY created_at DESC, id DESC
            LIMIT ?
        """
        params.append(int(limit))
        return self.db.execute_query(sql, params)

    def get_distinct_actions(self) -> List[str]:
        """Return all distinct audit action labels recorded so far."""
        rows = self.db.execute_query(
            "SELECT DISTINCT action FROM incident_history ORDER BY action ASC"
        )
        return [r["action"] for r in rows]

    def get_recent_activity(self, limit: int = 12) -> List[Dict[str, Any]]:
        """Return latest audit trail events for dashboard activity feeds."""
        return self.get_history(limit=limit)
