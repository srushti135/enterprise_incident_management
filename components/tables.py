"""Reusable data table and empty-state components."""

from __future__ import annotations

import html
from typing import List, Optional

import pandas as pd
import streamlit as st


def render_empty_state(title: str, message: str) -> None:
    """Display a clean enterprise empty-state panel."""
    st.markdown(
        f"""
        <div class="surface-card" style="text-align:center; padding: 2rem 1rem;">
            <div style="font-size: 1.05rem; font-weight: 600; color: #0F172A; margin-bottom: 0.35rem;">
                {html.escape(title)}
            </div>
            <div style="font-size: 0.88rem; color: #64748B;">
                {html.escape(message)}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_incident_table(
    df: pd.DataFrame,
    columns: Optional[List[str]] = None,
    height: int = 420,
) -> None:
    """Display a formatted Streamlit dataframe of incidents."""
    if df is None or df.empty:
        render_empty_state("No Matching Incidents", "Adjust your search or filter criteria to view incident records.")
        return

    default_cols = [
        "incident_code",
        "title",
        "category",
        "priority",
        "status",
        "sla_status",
        "employee_name",
        "support_team",
        "created_at",
        "due_at",
        "elapsed_hours",
        "remaining_hours",
    ]
    selected = [c for c in (columns or default_cols) if c in df.columns]
    view = df[selected].copy()

    rename_map = {
        "incident_code": "Incident ID",
        "title": "Title",
        "category": "Category",
        "priority": "Priority",
        "status": "Status",
        "sla_status": "SLA Status",
        "employee_name": "Assigned To",
        "department_name": "Department",
        "support_team": "Support Team",
        "created_at": "Created At",
        "due_at": "SLA Due At",
        "resolved_at": "Resolved At",
        "elapsed_hours": "Elapsed (hrs)",
        "remaining_hours": "Remaining (hrs)",
        "sla_target_hours": "SLA Target (hrs)",
    }
    view = view.rename(columns={k: v for k, v in rename_map.items() if k in view.columns})
    st.dataframe(view, width="stretch", hide_index=True, height=height)
