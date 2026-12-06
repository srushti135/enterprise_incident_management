"""Incident Management module: full CRUD, search, filtering, sorting, reassignment, and comments."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from config import PRIORITIES, RESOLVED_STATUSES, STATUSES
from database.db_manager import DatabaseManager
from modules.audit_history import AuditHistoryService
from modules.sla_engine import SLAEngine
from utils.date_utils import now_utc_str, parse_dt
from utils.validators import sanitize_text, validate_incident_payload

PRIORITY_RANK = {p: idx for idx, p in enumerate(PRIORITIES)}
STATUS_RANK = {s: idx for idx, s in enumerate(STATUSES)}


class IncidentManagementService:
    """Provides transactional incident CRUD, assignment tracking, comments, and SLA-enriched queries."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self.sla_engine = SLAEngine(db)
        self.audit = AuditHistoryService(db)

    def _generate_incident_code(self, conn) -> str:
        """Generate a unique sequential human-readable incident ID (INC-YYYY-XXXX)."""
        year = datetime.now().year
        row = conn.execute(
            "SELECT COALESCE(MAX(id), 0) AS max_id FROM incidents"
        ).fetchone()
        next_num = int(row["max_id"]) + 1
        while True:
            candidate = f"INC-{year}-{next_num:04d}"
            exists = conn.execute(
                "SELECT 1 FROM incidents WHERE incident_code = ?",
                (candidate,),
            ).fetchone()
            if not exists:
                return candidate
            next_num += 1

    def create_incident(
        self,
        title: str,
        description: str,
        category: str,
        priority: str,
        status: str = "Open",
        reporter_name: str = "IT Helpdesk",
        assigned_employee_id: Optional[int] = None,
        assigned_department_id: Optional[int] = None,
        support_team: Optional[str] = None,
        created_at: Optional[str] = None,
        due_at: Optional[str] = None,
        resolution_notes: Optional[str] = None,
        performed_by: str = "IT Administrator",
        is_synthetic: int = 0,
    ) -> Dict[str, Any]:
        """Validate, create, and audit a new IT incident record."""
        clean_title = sanitize_text(title)
        clean_desc = description.strip() if description else ""
        clean_reporter = sanitize_text(reporter_name)

        ok, err = validate_incident_payload(
            clean_title, clean_desc, category, priority, status, clean_reporter
        )
        if not ok:
            raise ValueError(err)

        created_ts = created_at or now_utc_str()
        if parse_dt(created_ts) is None:
            raise ValueError("Invalid creation timestamp format.")

        rules = self.sla_engine.get_sla_rules()
        computed_due = due_at or self.sla_engine.calculate_due_date(created_ts, priority, rules)

        acknowledged_ts = created_ts if status in ("In Progress", "Pending", "Resolved", "Closed") else None
        resolved_ts = created_ts if status in RESOLVED_STATUSES else None
        closed_ts = created_ts if status == "Closed" else None

        with self.db.transaction() as conn:
            # Resolve department & support team automatically from employee if omitted
            emp_name = None
            if assigned_employee_id is not None:
                emp_row = conn.execute(
                    "SELECT id, name, department_id, support_team FROM employees WHERE id = ?",
                    (int(assigned_employee_id),),
                ).fetchone()
                if not emp_row:
                    raise ValueError(f"Assigned employee ID {assigned_employee_id} does not exist.")
                emp_name = emp_row["name"]
                if assigned_department_id is None:
                    assigned_department_id = emp_row["department_id"]
                if not support_team:
                    support_team = emp_row["support_team"]

            incident_code = self._generate_incident_code(conn)
            cur = conn.execute(
                """
                INSERT INTO incidents (
                    incident_code, title, description, category, priority, status,
                    reporter_name, assigned_employee_id, assigned_department_id, support_team,
                    created_at, acknowledged_at, due_at, resolved_at, closed_at, updated_at,
                    resolution_notes, reopen_count, is_synthetic
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)
                """,
                (
                    incident_code,
                    clean_title,
                    clean_desc,
                    category,
                    priority,
                    status,
                    clean_reporter,
                    assigned_employee_id,
                    assigned_department_id,
                    support_team,
                    created_ts,
                    acknowledged_ts,
                    computed_due,
                    resolved_ts,
                    closed_ts,
                    created_ts,
                    resolution_notes.strip() if resolution_notes else None,
                    int(is_synthetic),
                ),
            )
            incident_id = cur.lastrowid

            if assigned_employee_id is not None or assigned_department_id is not None:
                conn.execute(
                    """
                    INSERT INTO incident_assignments
                    (incident_id, employee_id, department_id, assigned_by, assigned_at, notes)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        incident_id,
                        assigned_employee_id,
                        assigned_department_id,
                        performed_by,
                        created_ts,
                        "Initial ticket assignment",
                    ),
                )

            self.audit.log_action(
                incident_id=incident_id,
                incident_code=incident_code,
                action="CREATED",
                field_name="status",
                previous_value=None,
                new_value=status,
                details=f"Created '{clean_title}' | Priority: {priority} | Assigned: {emp_name or 'Unassigned'}",
                performed_by=performed_by,
                created_at=created_ts,
                conn=conn,
            )

        return self.get_incident_by_id(incident_id)

    def get_incident_by_id(self, incident_id: int) -> Optional[Dict[str, Any]]:
        """Retrieve a single incident with employee/department names and SLA metrics."""
        row = self.db.execute_one(
            """
            SELECT i.*, e.name AS employee_name, e.employee_code,
                   d.name AS department_name, d.code AS department_code
            FROM incidents i
            LEFT JOIN employees e ON i.assigned_employee_id = e.id
            LEFT JOIN departments d ON i.assigned_department_id = d.id
            WHERE i.id = ?
            """,
            (int(incident_id),),
        )
        if not row:
            return None
        sla_info = self.sla_engine.evaluate_incident_sla(row)
        row.update(sla_info)
        return row

    def list_incidents(
        self,
        search: Optional[str] = None,
        priorities: Optional[List[str]] = None,
        statuses: Optional[List[str]] = None,
        categories: Optional[List[str]] = None,
        department_ids: Optional[List[int]] = None,
        employee_id: Optional[int] = None,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        sort_by: str = "created_at",
        ascending: bool = False,
    ) -> pd.DataFrame:
        """Query incidents with filters, sorting, and live SLA calculations."""
        clauses: List[str] = []
        params: List[Any] = []

        if search and search.strip():
            like = f"%{search.strip()}%"
            clauses.append(
                "(i.incident_code LIKE ? OR i.title LIKE ? OR i.description LIKE ? "
                "OR i.reporter_name LIKE ? OR COALESCE(e.name, '') LIKE ?)"
            )
            params.extend([like, like, like, like, like])

        if priorities:
            placeholders = ",".join("?" for _ in priorities)
            clauses.append(f"i.priority IN ({placeholders})")
            params.extend(priorities)

        if statuses:
            placeholders = ",".join("?" for _ in statuses)
            clauses.append(f"i.status IN ({placeholders})")
            params.extend(statuses)

        if categories:
            placeholders = ",".join("?" for _ in categories)
            clauses.append(f"i.category IN ({placeholders})")
            params.extend(categories)

        if department_ids:
            placeholders = ",".join("?" for _ in department_ids)
            clauses.append(f"i.assigned_department_id IN ({placeholders})")
            params.extend([int(d) for d in department_ids])

        if employee_id is not None:
            clauses.append("i.assigned_employee_id = ?")
            params.append(int(employee_id))

        if start_date:
            clauses.append("date(i.created_at) >= date(?)")
            params.append(start_date)

        if end_date:
            clauses.append("date(i.created_at) <= date(?)")
            params.append(end_date)

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"""
            SELECT i.*, e.name AS employee_name, e.employee_code,
                   d.name AS department_name, d.code AS department_code
            FROM incidents i
            LEFT JOIN employees e ON i.assigned_employee_id = e.id
            LEFT JOIN departments d ON i.assigned_department_id = d.id
            {where_sql}
            ORDER BY i.created_at DESC
        """
        rows = self.db.execute_query(sql, params)
        df = self.sla_engine.enrich_incidents_df(rows)
        if df.empty:
            return df

        if sort_by == "priority":
            df["_sort_key"] = df["priority"].map(lambda x: PRIORITY_RANK.get(x, 99))
            df = df.sort_values("_sort_key", ascending=ascending).drop(columns=["_sort_key"])
        elif sort_by == "status":
            df["_sort_key"] = df["status"].map(lambda x: STATUS_RANK.get(x, 99))
            df = df.sort_values("_sort_key", ascending=ascending).drop(columns=["_sort_key"])
        elif sort_by in df.columns:
            df = df.sort_values(sort_by, ascending=ascending, na_position="last")

        return df.reset_index(drop=True)

    def update_incident(
        self,
        incident_id: int,
        title: Optional[str] = None,
        description: Optional[str] = None,
        category: Optional[str] = None,
        priority: Optional[str] = None,
        status: Optional[str] = None,
        assigned_employee_id: Optional[int] = -1,  # -1 sentinel = unchanged
        assigned_department_id: Optional[int] = -1,
        support_team: Optional[str] = None,
        resolution_notes: Optional[str] = None,
        performed_by: str = "IT Administrator",
        recalculate_due_on_priority_change: bool = True,
    ) -> Dict[str, Any]:
        """Update an incident atomically and write granular audit log entries."""
        existing = self.get_incident_by_id(incident_id)
        if not existing:
            raise ValueError(f"Incident ID {incident_id} not found.")

        new_title = sanitize_text(title) if title is not None else existing["title"]
        new_desc = description.strip() if description is not None else existing["description"]
        new_cat = category if category is not None else existing["category"]
        new_prio = priority if priority is not None else existing["priority"]
        new_status = status if status is not None else existing["status"]

        ok, err = validate_incident_payload(
            new_title, new_desc, new_cat, new_prio, new_status, existing["reporter_name"]
        )
        if not ok:
            raise ValueError(err)

        now = now_utc_str()
        new_emp_id = existing["assigned_employee_id"] if assigned_employee_id == -1 else assigned_employee_id
        new_dept_id = existing["assigned_department_id"] if assigned_department_id == -1 else assigned_department_id
        new_team = support_team if support_team is not None else existing["support_team"]
        new_notes = resolution_notes.strip() if resolution_notes is not None else existing["resolution_notes"]

        due_at = existing["due_at"]
        if new_prio != existing["priority"] and recalculate_due_on_priority_change:
            due_at = self.sla_engine.calculate_due_date(existing["created_at"], new_prio)

        acknowledged_at = existing["acknowledged_at"]
        if acknowledged_at is None and new_status in ("In Progress", "Pending", "Resolved", "Closed"):
            acknowledged_at = now

        resolved_at = existing["resolved_at"]
        closed_at = existing["closed_at"]
        reopen_count = int(existing.get("reopen_count", 0))

        # Handle reopen tracking when moving from Resolved/Closed back to active state
        if existing["status"] in RESOLVED_STATUSES and new_status not in RESOLVED_STATUSES:
            reopen_count += 1
            resolved_at = None
            closed_at = None
        elif new_status == "Resolved" and existing["status"] != "Resolved":
            resolved_at = resolved_at or now
        elif new_status == "Closed" and existing["status"] != "Closed":
            resolved_at = resolved_at or now
            closed_at = now

        with self.db.transaction() as conn:
            emp_name_new = existing.get("employee_name")
            if new_emp_id != existing["assigned_employee_id"]:
                if new_emp_id is not None:
                    erow = conn.execute(
                        "SELECT id, name, department_id, support_team FROM employees WHERE id = ?",
                        (int(new_emp_id),),
                    ).fetchone()
                    if not erow:
                        raise ValueError(f"Assigned employee ID {new_emp_id} not found.")
                    emp_name_new = erow["name"]
                    if assigned_department_id == -1:
                        new_dept_id = erow["department_id"]
                    if support_team is None:
                        new_team = erow["support_team"]
                else:
                    emp_name_new = "Unassigned"

                conn.execute(
                    "UPDATE incident_assignments SET unassigned_at = ? WHERE incident_id = ? AND unassigned_at IS NULL",
                    (now, incident_id),
                )
                if new_emp_id is not None:
                    conn.execute(
                        """
                        INSERT INTO incident_assignments
                        (incident_id, employee_id, department_id, assigned_by, assigned_at, notes)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (incident_id, new_emp_id, new_dept_id, performed_by, now, "Ticket reassigned"),
                    )

            conn.execute(
                """
                UPDATE incidents
                SET title = ?, description = ?, category = ?, priority = ?, status = ?,
                    assigned_employee_id = ?, assigned_department_id = ?, support_team = ?,
                    acknowledged_at = ?, due_at = ?, resolved_at = ?, closed_at = ?,
                    updated_at = ?, resolution_notes = ?, reopen_count = ?
                WHERE id = ?
                """,
                (
                    new_title, new_desc, new_cat, new_prio, new_status,
                    new_emp_id, new_dept_id, new_team,
                    acknowledged_at, due_at, resolved_at, closed_at,
                    now, new_notes, reopen_count, incident_id,
                ),
            )

            # Record detailed audit entries for each significant change
            code = existing["incident_code"]
            if new_prio != existing["priority"]:
                self.audit.log_action(
                    incident_id, code, "PRIORITY_CHANGED", "priority",
                    existing["priority"], new_prio,
                    f"Priority changed from {existing['priority']} to {new_prio}",
                    performed_by, now, conn=conn,
                )

            if new_status != existing["status"]:
                action_label = "STATUS_CHANGED"
                if existing["status"] in RESOLVED_STATUSES and new_status not in RESOLVED_STATUSES:
                    action_label = "REOPENED"
                elif new_status == "Resolved":
                    action_label = "RESOLVED"
                elif new_status == "Closed":
                    action_label = "CLOSED"
                self.audit.log_action(
                    incident_id, code, action_label, "status",
                    existing["status"], new_status,
                    f"Status transitioned from {existing['status']} to {new_status}",
                    performed_by, now, conn=conn,
                )

            if new_emp_id != existing["assigned_employee_id"]:
                self.audit.log_action(
                    incident_id, code, "REASSIGNED", "assigned_employee_id",
                    existing.get("employee_name") or "Unassigned",
                    emp_name_new or "Unassigned",
                    f"Assignee updated from {existing.get('employee_name') or 'Unassigned'} to {emp_name_new or 'Unassigned'}",
                    performed_by, now, conn=conn,
                )

            if (new_title != existing["title"] or new_desc != existing["description"]
                    or new_cat != existing["category"] or (new_notes or "") != (existing["resolution_notes"] or "")):
                self.audit.log_action(
                    incident_id, code, "UPDATED", "details",
                    None, None,
                    "Updated ticket title, description, category, or resolution notes",
                    performed_by, now, conn=conn,
                )

        return self.get_incident_by_id(incident_id)

    def delete_incident(self, incident_id: int, performed_by: str = "IT Administrator") -> str:
        """Delete an incident and preserve an audit record of the deletion."""
        existing = self.get_incident_by_id(incident_id)
        if not existing:
            raise ValueError(f"Incident ID {incident_id} not found.")

        now = now_utc_str()
        code = existing["incident_code"]
        with self.db.transaction() as conn:
            self.audit.log_action(
                incident_id=None,
                incident_code=code,
                action="DELETED",
                field_name="incident",
                previous_value=existing["title"],
                new_value=None,
                details=f"Incident {code} ('{existing['title']}') deleted permanently",
                performed_by=performed_by,
                created_at=now,
                conn=conn,
            )
            conn.execute("DELETE FROM incidents WHERE id = ?", (int(incident_id),))
        return code

    def add_comment(
        self,
        incident_id: int,
        author_name: str,
        comment_text: str,
        is_internal: bool = False,
    ) -> None:
        """Attach a work note or customer comment to an incident."""
        if not comment_text or len(comment_text.strip()) < 2:
            raise ValueError("Comment text cannot be empty.")
        existing = self.get_incident_by_id(incident_id)
        if not existing:
            raise ValueError(f"Incident ID {incident_id} not found.")
        now = now_utc_str()
        with self.db.transaction() as conn:
            conn.execute(
                """
                INSERT INTO comments (incident_id, author_name, comment_text, is_internal, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (int(incident_id), sanitize_text(author_name) or "Support Agent", comment_text.strip(), int(is_internal), now),
            )
            self.audit.log_action(
                incident_id,
                existing["incident_code"],
                "COMMENT_ADDED",
                "comments",
                None,
                "Internal Note" if is_internal else "Public Comment",
                comment_text.strip()[:160],
                author_name or "Support Agent",
                now,
                conn=conn,
            )

    def get_comments(self, incident_id: int) -> List[Dict[str, Any]]:
        """Fetch comments for a given incident ordered newest first."""
        return self.db.execute_query(
            """
            SELECT id, incident_id, author_name, comment_text, is_internal, created_at
            FROM comments
            WHERE incident_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (int(incident_id),),
        )
