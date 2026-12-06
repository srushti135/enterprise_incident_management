"""Advanced KPI Analytics Engine: computes genuine IT service metrics from SQLite data."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from config import ACTIVE_STATUSES, CATEGORIES, PRIORITIES, RESOLVED_STATUSES

KPI_DEFINITIONS: Dict[str, Dict[str, str]] = {
    "mttr_hours": {
        "name": "Mean Time to Resolve (MTTR)",
        "formula": "SUM(resolved_at - created_at) / COUNT(resolved or closed incidents)",
        "description": "Average elapsed hours to resolve incidents across all Resolved and Closed tickets.",
    },
    "mtta_hours": {
        "name": "Mean Time to Acknowledge (MTTA)",
        "formula": "SUM(acknowledged_at - created_at) / COUNT(acknowledged incidents)",
        "description": "Average elapsed hours from ticket creation to first engineer acknowledgement (only calculated where acknowledgement timestamps exist).",
    },
    "sla_compliance_rate": {
        "name": "SLA Compliance Rate",
        "formula": "(Compliant Incidents / Total Incidents) * 100",
        "description": "Percentage of incidents currently within SLA or resolved before their SLA deadline.",
    },
    "resolution_rate": {
        "name": "Incident Resolution Rate",
        "formula": "(Resolved + Closed Incidents / Total Incidents) * 100",
        "description": "Share of total logged incidents that have reached a Resolved or Closed state.",
    },
    "reopened_rate": {
        "name": "Reopened Incident Rate",
        "formula": "(Incidents with reopen_count > 0 / Total Incidents) * 100",
        "description": "Percentage of incidents reopened after previously being marked Resolved or Closed.",
    },
    "open_backlog": {
        "name": "Open Incident Backlog",
        "formula": "COUNT(status IN ('Open', 'In Progress', 'Pending'))",
        "description": "Total active unresolved incidents currently requiring engineering attention.",
    },
    "avg_ticket_age_hours": {
        "name": "Average Backlog Ticket Age",
        "formula": "AVG(NOW - created_at) for active unresolved incidents",
        "description": "Mean age in hours of currently open/in-progress/pending backlog tickets.",
    },
    "monthly_growth_pct": {
        "name": "Monthly Incident Growth",
        "formula": "((Latest Month Count - Previous Month Count) / Previous Month Count) * 100",
        "description": "Month-over-month percentage change in incoming incident volume between the two most recent months.",
    },
}


class AnalyticsEngine:
    """Computes organizational KPIs, trend series, heatmaps, and distributions from real records."""

    @staticmethod
    def compute_kpis(df: pd.DataFrame) -> Dict[str, Any]:
        """Compute all 9 required KPIs cleanly without fabricating missing fields."""
        if df is None or df.empty:
            return {
                "total_incidents": 0,
                "open_incidents": 0,
                "in_progress_incidents": 0,
                "pending_incidents": 0,
                "resolved_incidents": 0,
                "closed_incidents": 0,
                "critical_incidents": 0,
                "open_backlog": 0,
                "mttr_hours": None,
                "mtta_hours": None,
                "mtta_sample_count": 0,
                "sla_compliance_rate": 0.0,
                "resolution_rate": 0.0,
                "reopened_rate": 0.0,
                "reopened_count": 0,
                "avg_ticket_age_hours": None,
                "monthly_growth_pct": None,
                "priority_distribution": {p: {"count": 0, "pct": 0.0} for p in PRIORITIES},
            }

        total = len(df)
        open_cnt = int((df["status"] == "Open").sum())
        in_prog_cnt = int((df["status"] == "In Progress").sum())
        pending_cnt = int((df["status"] == "Pending").sum())
        resolved_cnt = int((df["status"] == "Resolved").sum())
        closed_cnt = int((df["status"] == "Closed").sum())
        critical_cnt = int((df["priority"] == "Critical").sum())

        backlog_df = df[df["status"].isin(ACTIVE_STATUSES)]
        open_backlog = len(backlog_df)

        # 1. MTTR (strictly over resolved/closed rows with valid resolution_hours)
        res_hours = df.loc[df["status"].isin(RESOLVED_STATUSES), "resolution_hours"].dropna()
        mttr_hours = round(float(res_hours.mean()), 2) if not res_hours.empty else None

        # 2. MTTA (strictly where acknowledgement_hours exists)
        ack_hours = df["acknowledgement_hours"].dropna() if "acknowledgement_hours" in df.columns else pd.Series(dtype=float)
        mtta_hours = round(float(ack_hours.mean()), 2) if not ack_hours.empty else None
        mtta_sample_count = int(len(ack_hours))

        # 3. SLA Compliance Rate
        compliant_cnt = int(df["sla_compliant"].sum()) if "sla_compliant" in df.columns else 0
        sla_compliance_rate = round((compliant_cnt / total) * 100.0, 2) if total > 0 else 0.0

        # 4. Resolution Rate
        resolved_total = resolved_cnt + closed_cnt
        resolution_rate = round((resolved_total / total) * 100.0, 2) if total > 0 else 0.0

        # 5. Reopened Incident Rate
        reopened_cnt = int((df["reopen_count"].fillna(0) > 0).sum()) if "reopen_count" in df.columns else 0
        reopened_rate = round((reopened_cnt / total) * 100.0, 2) if total > 0 else 0.0

        # 7. Average Ticket Age (backlog)
        avg_ticket_age_hours = (
            round(float(backlog_df["elapsed_hours"].mean()), 2)
            if not backlog_df.empty and "elapsed_hours" in backlog_df.columns
            else None
        )

        # 8. Priority Distribution
        prio_dist: Dict[str, Dict[str, Any]] = {}
        for p in PRIORITIES:
            cnt = int((df["priority"] == p).sum())
            prio_dist[p] = {"count": cnt, "pct": round((cnt / total) * 100.0, 1) if total else 0.0}

        # 9. Monthly Incident Growth
        monthly_df = AnalyticsEngine.monthly_trends(df)
        monthly_growth_pct: Optional[float] = None
        if len(monthly_df) >= 2:
            prev_val = float(monthly_df.iloc[-2]["total_incidents"])
            curr_val = float(monthly_df.iloc[-1]["total_incidents"])
            if prev_val > 0:
                monthly_growth_pct = round(((curr_val - prev_val) / prev_val) * 100.0, 2)

        return {
            "total_incidents": total,
            "open_incidents": open_cnt,
            "in_progress_incidents": in_prog_cnt,
            "pending_incidents": pending_cnt,
            "resolved_incidents": resolved_cnt,
            "closed_incidents": closed_cnt,
            "critical_incidents": critical_cnt,
            "open_backlog": open_backlog,
            "mttr_hours": mttr_hours,
            "mtta_hours": mtta_hours,
            "mtta_sample_count": mtta_sample_count,
            "sla_compliance_rate": sla_compliance_rate,
            "resolution_rate": resolution_rate,
            "reopened_rate": reopened_rate,
            "reopened_count": reopened_cnt,
            "avg_ticket_age_hours": avg_ticket_age_hours,
            "monthly_growth_pct": monthly_growth_pct,
            "priority_distribution": prio_dist,
        }

    @staticmethod
    def monthly_trends(df: pd.DataFrame) -> pd.DataFrame:
        """Aggregate monthly ticket volume, resolutions, SLA compliance, and MTTR."""
        if df is None or df.empty:
            return pd.DataFrame(
                columns=["month", "total_incidents", "resolved_incidents", "breached_incidents", "sla_compliance_pct", "avg_mttr_hours"]
            )
        work = df.copy()
        work["created_dt"] = pd.to_datetime(work["created_at"], errors="coerce")
        work = work.dropna(subset=["created_dt"])
        if work.empty:
            return pd.DataFrame()
        work["month"] = work["created_dt"].dt.strftime("%Y-%m")

        rows = []
        for month, grp in work.groupby("month", sort=True):
            total = len(grp)
            resolved = int(grp["status"].isin(RESOLVED_STATUSES).sum())
            breached = int(grp["is_breached"].sum()) if "is_breached" in grp.columns else 0
            compliant = total - breached
            sla_pct = round((compliant / total) * 100.0, 1) if total else 0.0
            res_vals = grp["resolution_hours"].dropna() if "resolution_hours" in grp.columns else pd.Series(dtype=float)
            mttr = round(float(res_vals.mean()), 2) if not res_vals.empty else None
            rows.append(
                {
                    "month": month,
                    "total_incidents": total,
                    "resolved_incidents": resolved,
                    "breached_incidents": breached,
                    "sla_compliance_pct": sla_pct,
                    "avg_mttr_hours": mttr,
                }
            )
        return pd.DataFrame(rows).sort_values("month").reset_index(drop=True)

    @staticmethod
    def category_analysis(df: pd.DataFrame) -> pd.DataFrame:
        """Compute volume, breach count, SLA rate, and MTTR by incident category."""
        if df is None or df.empty:
            return pd.DataFrame()
        rows = []
        for cat in sorted(df["category"].dropna().unique()):
            sub = df[df["category"] == cat]
            total = len(sub)
            breached = int(sub["is_breached"].sum()) if "is_breached" in sub.columns else 0
            sla_pct = round(((total - breached) / total) * 100.0, 1) if total else 0.0
            res_vals = sub["resolution_hours"].dropna() if "resolution_hours" in sub.columns else pd.Series(dtype=float)
            mttr = round(float(res_vals.mean()), 2) if not res_vals.empty else None
            rows.append(
                {
                    "category": cat,
                    "total_incidents": total,
                    "open_backlog": int(sub["status"].isin(ACTIVE_STATUSES).sum()),
                    "breached_incidents": breached,
                    "sla_compliance_pct": sla_pct,
                    "avg_mttr_hours": mttr,
                }
            )
        return pd.DataFrame(rows).sort_values("total_incidents", ascending=False).reset_index(drop=True)

    @staticmethod
    def day_hour_heatmap(df: pd.DataFrame) -> pd.DataFrame:
        """Build a Day-of-Week x Hour-of-Day incident creation matrix."""
        days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
        if df is None or df.empty:
            return pd.DataFrame(0, index=days, columns=list(range(24)))

        work = df.copy()
        work["dt"] = pd.to_datetime(work["created_at"], errors="coerce")
        work = work.dropna(subset=["dt"])
        work["day_name"] = work["dt"].dt.day_name()
        work["hour"] = work["dt"].dt.hour

        pivot = pd.pivot_table(
            work,
            index="day_name",
            columns="hour",
            values="incident_code",
            aggfunc="count",
            fill_value=0,
        )
        pivot = pivot.reindex(index=days, columns=list(range(24)), fill_value=0)
        return pivot

    @staticmethod
    def priority_status_matrix(df: pd.DataFrame) -> pd.DataFrame:
        """Cross-tabulate Priority vs Status counts."""
        if df is None or df.empty:
            return pd.DataFrame()
        ct = pd.crosstab(df["priority"], df["status"])
        return ct.reindex(index=PRIORITIES, fill_value=0)
