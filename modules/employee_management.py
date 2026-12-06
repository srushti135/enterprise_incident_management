"""Employee and Support Team Management module with workload and performance metrics."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import pandas as pd

from config import ACTIVE_STATUSES, RESOLVED_STATUSES
from database.db_manager import DatabaseManager
from modules.sla_engine import SLAEngine
from utils.date_utils import now_utc_str
from utils.validators import sanitize_text, validate_employee_payload


class EmployeeManagementService:
    """Manages IT support personnel, departments, workloads, and team performance."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db
        self.sla_engine = SLAEngine(db)

    def list_departments(self) -> List[Dict[str, Any]]:
        """Return all departments ordered by name."""
        return self.db.execute_query(
            "SELECT id, name, code, lead_name, description, created_at FROM departments ORDER BY name ASC"
        )

    def list_employees(self, active_only: bool = False) -> List[Dict[str, Any]]:
        """Return employees joined with department information."""
        where = "WHERE e.active_status = 1" if active_only else ""
        return self.db.execute_query(
            f"""
            SELECT e.*, d.name AS department_name, d.code AS department_code
            FROM employees e
            JOIN departments d ON e.department_id = d.id
            {where}
            ORDER BY e.name ASC
            """
        )

    def _generate_employee_code(self, conn) -> str:
        row = conn.execute("SELECT COALESCE(MAX(id), 0) AS max_id FROM employees").fetchone()
        next_num = 1001 + int(row["max_id"])
        while True:
            code = f"EMP-{next_num}"
            exists = conn.execute("SELECT 1 FROM employees WHERE employee_code = ?", (code,)).fetchone()
            if not exists:
                return code
            next_num += 1

    def create_employee(
        self,
        name: str,
        email: str,
        department_id: int,
        designation: str,
        support_team: str,
        active_status: int = 1,
        employee_code: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Validate and add a new support employee."""
        clean_name = sanitize_text(name)
        clean_email = sanitize_text(email).lower()
        clean_desig = sanitize_text(designation)
        clean_team = sanitize_text(support_team)

        ok, err = validate_employee_payload(clean_name, clean_email, clean_desig, clean_team, department_id)
        if not ok:
            raise ValueError(err)

        now = now_utc_str()
        with self.db.transaction() as conn:
            dup = conn.execute("SELECT 1 FROM employees WHERE LOWER(email) = ?", (clean_email,)).fetchone()
            if dup:
                raise ValueError(f"An employee with email '{clean_email}' already exists.")
            code = sanitize_text(employee_code) if employee_code else self._generate_employee_code(conn)
            cur = conn.execute(
                """
                INSERT INTO employees (
                    employee_code, name, email, department_id, designation,
                    support_team, active_status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (code, clean_name, clean_email, int(department_id), clean_desig, clean_team, int(active_status), now, now),
            )
            emp_id = cur.lastrowid
        return self.get_employee_by_id(emp_id)

    def get_employee_by_id(self, employee_id: int) -> Optional[Dict[str, Any]]:
        """Fetch single employee with department name."""
        return self.db.execute_one(
            """
            SELECT e.*, d.name AS department_name, d.code AS department_code
            FROM employees e
            JOIN departments d ON e.department_id = d.id
            WHERE e.id = ?
            """,
            (int(employee_id),),
        )

    def update_employee(
        self,
        employee_id: int,
        name: str,
        email: str,
        department_id: int,
        designation: str,
        support_team: str,
        active_status: int,
    ) -> Dict[str, Any]:
        """Update employee profile details."""
        existing = self.get_employee_by_id(employee_id)
        if not existing:
            raise ValueError(f"Employee ID {employee_id} not found.")

        clean_name = sanitize_text(name)
        clean_email = sanitize_text(email).lower()
        clean_desig = sanitize_text(designation)
        clean_team = sanitize_text(support_team)

        ok, err = validate_employee_payload(clean_name, clean_email, clean_desig, clean_team, department_id)
        if not ok:
            raise ValueError(err)

        now = now_utc_str()
        with self.db.transaction() as conn:
            dup = conn.execute(
                "SELECT 1 FROM employees WHERE LOWER(email) = ? AND id != ?",
                (clean_email, int(employee_id)),
            ).fetchone()
            if dup:
                raise ValueError(f"Another employee already uses email '{clean_email}'.")

            conn.execute(
                """
                UPDATE employees
                SET name = ?, email = ?, department_id = ?, designation = ?,
                    support_team = ?, active_status = ?, updated_at = ?
                WHERE id = ?
                """,
                (clean_name, clean_email, int(department_id), clean_desig, clean_team, int(active_status), now, int(employee_id)),
            )
        return self.get_employee_by_id(employee_id)

    def get_employee_performance_df(self, incidents_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Compute assigned, active pending, resolved counts, avg resolution time, and SLA rate per employee."""
        employees = self.list_employees(active_only=False)
        if not employees:
            return pd.DataFrame()

        if incidents_df is None:
            raw_incidents = self.db.execute_query("SELECT * FROM incidents")
            incidents_df = self.sla_engine.enrich_incidents_df(raw_incidents)

        records = []
        for emp in employees:
            if incidents_df.empty:
                sub = pd.DataFrame()
            else:
                sub = incidents_df[incidents_df["assigned_employee_id"] == emp["id"]]

            total_assigned = len(sub)
            active_pending = int(sub["status"].isin(ACTIVE_STATUSES).sum()) if total_assigned else 0
            resolved_cnt = int(sub["status"].isin(RESOLVED_STATUSES).sum()) if total_assigned else 0
            breached_cnt = int(sub["is_breached"].sum()) if total_assigned else 0
            sla_comp_pct = round(((total_assigned - breached_cnt) / total_assigned) * 100.0, 1) if total_assigned else 100.0

            res_series = sub["resolution_hours"].dropna() if (total_assigned and "resolution_hours" in sub.columns) else pd.Series(dtype=float)
            avg_res = round(float(res_series.mean()), 2) if not res_series.empty else None

            records.append(
                {
                    "employee_id": emp["id"],
                    "employee_code": emp["employee_code"],
                    "employee_name": emp["name"],
                    "email": emp["email"],
                    "department_name": emp["department_name"],
                    "designation": emp["designation"],
                    "support_team": emp["support_team"],
                    "active_status": "Active" if emp["active_status"] == 1 else "Inactive",
                    "total_assigned": total_assigned,
                    "active_workload": active_pending,
                    "resolved_tickets": resolved_cnt,
                    "breached_tickets": breached_cnt,
                    "sla_compliance_pct": sla_comp_pct,
                    "avg_resolution_hours": avg_res,
                }
            )

        return pd.DataFrame(records).sort_values(["total_assigned", "resolved_tickets"], ascending=False).reset_index(drop=True)

    def get_team_performance_df(self, incidents_df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """Aggregate workload, resolution time, and SLA compliance by support team."""
        emp_perf = self.get_employee_performance_df(incidents_df=incidents_df)
        if emp_perf.empty:
            return pd.DataFrame()

        if incidents_df is None:
            raw_incidents = self.db.execute_query("SELECT * FROM incidents")
            incidents_df = self.sla_engine.enrich_incidents_df(raw_incidents)

        teams = sorted(emp_perf["support_team"].dropna().unique().tolist())
        rows = []
        for team in teams:
            team_emps = emp_perf[emp_perf["support_team"] == team]
            headcount = int((team_emps["active_status"] == "Active").sum())
            if incidents_df.empty:
                sub = pd.DataFrame()
            else:
                sub = incidents_df[incidents_df["support_team"] == team]
            total = len(sub)
            active = int(sub["status"].isin(ACTIVE_STATUSES).sum()) if total else 0
            resolved = int(sub["status"].isin(RESOLVED_STATUSES).sum()) if total else 0
            breached = int(sub["is_breached"].sum()) if total else 0
            sla_pct = round(((total - breached) / total) * 100.0, 1) if total else 100.0
            res_series = sub["resolution_hours"].dropna() if (total and "resolution_hours" in sub.columns) else pd.Series(dtype=float)
            avg_res = round(float(res_series.mean()), 2) if not res_series.empty else None

            rows.append(
                {
                    "support_team": team,
                    "active_engineers": headcount,
                    "total_incidents": total,
                    "active_backlog": active,
                    "resolved_incidents": resolved,
                    "breached_incidents": breached,
                    "sla_compliance_pct": sla_pct,
                    "avg_resolution_hours": avg_res,
                }
            )

        return pd.DataFrame(rows).sort_values("total_incidents", ascending=False).reset_index(drop=True)
