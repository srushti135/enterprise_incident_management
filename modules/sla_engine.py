"""SLA Monitoring Engine: deadline calculation, breach detection, and compliance analytics."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

import pandas as pd

from config import ACTIVE_STATUSES, DEFAULT_SLA_RULES, PRIORITIES, RESOLVED_STATUSES
from database.db_manager import DatabaseManager
from utils.date_utils import add_hours, now_utc_str, parse_dt
from utils.validators import validate_sla_rule


class SLAEngine:
    """Calculates SLA deadlines, elapsed hours, and compliance states.

    Uses elapsed wall-clock hours in v1. Designed so business-hour calendars and
    Pending-state pauses can be plugged into `calculate_due_date` and
    `evaluate_incident_sla` without changing callers.
    """

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    def get_sla_rules(self) -> Dict[str, Dict[str, Any]]:
        """Load active SLA rules indexed by priority."""
        rows = self.db.execute_query(
            "SELECT id, priority, target_hours, warning_threshold_pct, business_hours_only, description, updated_at FROM sla_rules"
        )
        if not rows:
            return {
                p: {
                    "priority": p,
                    "target_hours": float(v["target_hours"]),
                    "warning_threshold_pct": float(v["warning_threshold_pct"]),
                    "business_hours_only": int(v["business_hours_only"]),
                    "description": v["description"],
                }
                for p, v in DEFAULT_SLA_RULES.items()
            }
        return {r["priority"]: dict(r) for r in rows}

    def update_sla_rule(
        self,
        priority: str,
        target_hours: float,
        warning_threshold_pct: float,
        business_hours_only: int = 0,
        description: Optional[str] = None,
    ) -> None:
        """Update an SLA target rule and validate thresholds."""
        if priority not in PRIORITIES:
            raise ValueError(f"Unsupported priority: {priority}")
        ok, msg = validate_sla_rule(target_hours, warning_threshold_pct)
        if not ok:
            raise ValueError(msg)

        now = now_utc_str()
        with self.db.transaction() as conn:
            conn.execute(
                """
                UPDATE sla_rules
                SET target_hours = ?, warning_threshold_pct = ?, business_hours_only = ?,
                    description = COALESCE(?, description), updated_at = ?
                WHERE priority = ?
                """,
                (
                    float(target_hours),
                    float(warning_threshold_pct),
                    int(business_hours_only),
                    description,
                    now,
                    priority,
                ),
            )

    def calculate_due_date(
        self,
        created_at: str | datetime,
        priority: str,
        rules_map: Optional[Dict[str, Dict[str, Any]]] = None,
    ) -> str:
        """Compute SLA deadline timestamp from creation time and priority target."""
        rules = rules_map or self.get_sla_rules()
        target_hours = float(rules.get(priority, {}).get("target_hours", 24.0))
        return add_hours(created_at, target_hours)

    def evaluate_incident_sla(
        self,
        incident: Dict[str, Any],
        rules_map: Optional[Dict[str, Dict[str, Any]]] = None,
        reference_time: Optional[datetime] = None,
    ) -> Dict[str, Any]:
        """Evaluate SLA status, elapsed hours, remaining hours, and breach flags for an incident."""
        rules = rules_map or self.get_sla_rules()
        priority = incident.get("priority", "Medium")
        rule = rules.get(priority, {"target_hours": 24.0, "warning_threshold_pct": 75.0})

        target_hours = float(rule["target_hours"])
        warning_pct = float(rule.get("warning_threshold_pct", 75.0))

        now = reference_time or datetime.now()
        created_dt = parse_dt(incident.get("created_at")) or now
        due_dt = parse_dt(incident.get("due_at"))
        if due_dt is None:
            due_dt = parse_dt(add_hours(created_dt, target_hours)) or created_dt

        ack_dt = parse_dt(incident.get("acknowledged_at"))
        ack_hours = (
            round(max(0.0, (ack_dt - created_dt).total_seconds() / 3600.0), 2)
            if ack_dt is not None
            else None
        )

        status = incident.get("status", "Open")
        if status in RESOLVED_STATUSES:
            end_dt = parse_dt(incident.get("resolved_at")) or parse_dt(incident.get("closed_at")) or parse_dt(incident.get("updated_at")) or now
            elapsed = round(max(0.0, (end_dt - created_dt).total_seconds() / 3600.0), 2)
            resolution_hours = elapsed
            remaining = round((due_dt - end_dt).total_seconds() / 3600.0, 2)
            if end_dt <= due_dt:
                sla_status = "Resolved Within SLA"
                is_breached = False
            else:
                sla_status = "Resolved After SLA"
                is_breached = True
            is_overdue = False
        else:
            elapsed = round(max(0.0, (now - created_dt).total_seconds() / 3600.0), 2)
            resolution_hours = None
            remaining = round((due_dt - now).total_seconds() / 3600.0, 2)
            progress_pct = (elapsed / target_hours * 100.0) if target_hours > 0 else 100.0
            if now > due_dt:
                sla_status = "Breached"
                is_breached = True
                is_overdue = True
            elif progress_pct >= warning_pct:
                sla_status = "Approaching Deadline"
                is_breached = False
                is_overdue = False
            else:
                sla_status = "Within SLA"
                is_breached = False
                is_overdue = False

        progress_pct = round((elapsed / target_hours * 100.0), 1) if target_hours > 0 else 0.0

        return {
            "sla_target_hours": target_hours,
            "elapsed_hours": elapsed,
            "resolution_hours": resolution_hours,
            "acknowledgement_hours": ack_hours,
            "remaining_hours": remaining,
            "sla_progress_pct": progress_pct,
            "sla_status": sla_status,
            "sla_compliant": not is_breached,
            "is_breached": is_breached,
            "is_overdue": is_overdue,
        }

    def enrich_incidents_df(
        self,
        incidents: List[Dict[str, Any]] | pd.DataFrame,
        reference_time: Optional[datetime] = None,
    ) -> pd.DataFrame:
        """Attach calculated SLA columns to a list of incident dicts or DataFrame."""
        if isinstance(incidents, pd.DataFrame):
            if incidents.empty:
                return incidents.copy()
            records = incidents.to_dict(orient="records")
        else:
            records = list(incidents)

        if not records:
            return pd.DataFrame()

        rules = self.get_sla_rules()
        ref = reference_time or datetime.now()
        enriched: List[Dict[str, Any]] = []
        for row in records:
            sla_metrics = self.evaluate_incident_sla(row, rules_map=rules, reference_time=ref)
            merged = dict(row)
            merged.update(sla_metrics)
            enriched.append(merged)
        return pd.DataFrame(enriched)

    def get_sla_summary(self, df: pd.DataFrame) -> Dict[str, Any]:
        """Compute aggregate and priority-wise SLA compliance statistics."""
        if df is None or df.empty:
            empty_priority = pd.DataFrame(
                columns=["priority", "total", "compliant", "breached", "approaching", "compliance_pct", "avg_elapsed_hours"]
            )
            return {
                "total": 0,
                "compliant_count": 0,
                "breached_count": 0,
                "active_breached_count": 0,
                "approaching_count": 0,
                "within_sla_count": 0,
                "resolved_within_count": 0,
                "resolved_after_count": 0,
                "compliance_pct": 0.0,
                "priority_breakdown": empty_priority,
            }

        total = len(df)
        compliant_count = int(df["sla_compliant"].sum())
        breached_count = int(df["is_breached"].sum())
        active_breached_count = int(df["is_overdue"].sum())
        approaching_count = int((df["sla_status"] == "Approaching Deadline").sum())
        within_sla_count = int((df["sla_status"] == "Within SLA").sum())
        resolved_within_count = int((df["sla_status"] == "Resolved Within SLA").sum())
        resolved_after_count = int((df["sla_status"] == "Resolved After SLA").sum())
        compliance_pct = round((compliant_count / total) * 100.0, 2) if total > 0 else 0.0

        rows = []
        for p in PRIORITIES:
            sub = df[df["priority"] == p]
            cnt = len(sub)
            comp = int(sub["sla_compliant"].sum()) if cnt else 0
            br = int(sub["is_breached"].sum()) if cnt else 0
            app = int((sub["sla_status"] == "Approaching Deadline").sum()) if cnt else 0
            pct = round((comp / cnt) * 100.0, 1) if cnt else 0.0
            avg_el = round(float(sub["elapsed_hours"].mean()), 2) if cnt else 0.0
            rows.append(
                {
                    "priority": p,
                    "total": cnt,
                    "compliant": comp,
                    "breached": br,
                    "approaching": app,
                    "compliance_pct": pct,
                    "avg_elapsed_hours": avg_el,
                }
            )
        priority_breakdown = pd.DataFrame(rows)

        return {
            "total": total,
            "compliant_count": compliant_count,
            "breached_count": breached_count,
            "active_breached_count": active_breached_count,
            "approaching_count": approaching_count,
            "within_sla_count": within_sla_count,
            "resolved_within_count": resolved_within_count,
            "resolved_after_count": resolved_after_count,
            "compliance_pct": compliance_pct,
            "priority_breakdown": priority_breakdown,
        }
