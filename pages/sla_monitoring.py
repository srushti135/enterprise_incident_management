"""Page 4: SLA Monitoring Engine."""

from __future__ import annotations

from typing import Dict

import pandas as pd
import streamlit as st

from components.charts import chart_priority_sla_bar, chart_sla_status_donut
from components.metric_cards import render_kpi_row
from components.sidebar import render_page_header
from components.tables import render_empty_state, render_incident_table
from modules.incident_management import IncidentManagementService
from modules.sla_engine import SLAEngine


def render_sla_monitoring_page(services: Dict[str, object]) -> None:
    render_page_header(
        "SLA Monitoring Engine",
        "Automated elapsed-hour SLA deadline tracking, breach detection, approaching-deadline alerts, and priority compliance breakdown.",
    )

    inc_svc: IncidentManagementService = services["incidents"]
    sla_engine: SLAEngine = services["sla"]

    df = inc_svc.list_incidents()
    rules = sla_engine.get_sla_rules()

    # Configurable SLA Targets Reference Banner
    rule_summary = " | ".join(
        f"**{p}:** {rules[p]['target_hours']:.0f} hrs (Warn at {rules[p]['warning_threshold_pct']:.0f}%)"
        for p in ["Critical", "High", "Medium", "Low"]
        if p in rules
    )
    st.info(
        f"**Active Configurable SLA Targets (Demo Values, Elapsed-Hour Mode):** {rule_summary}. "
        "Update thresholds anytime in *Settings and Configuration*."
    )

    if df.empty:
        render_empty_state("No Incident Records", "Create incidents or load demo data to monitor SLA compliance.")
        return

    summary = sla_engine.get_sla_summary(df)

    cards = [
        {"label": "Overall SLA Compliance", "value": f"{summary['compliance_pct']:.1f}%", "subtitle": f"{summary['compliant_count']} of {summary['total']} compliant", "accent": "#10B981"},
        {"label": "Active Overdue (Breached)", "value": summary["active_breached_count"], "subtitle": "Unresolved tickets past due_at", "accent": "#EF4444"},
        {"label": "Approaching Deadline", "value": summary["approaching_count"], "subtitle": "Above warning threshold", "accent": "#F59E0B"},
        {"label": "Within SLA (Active)", "value": summary["within_sla_count"], "subtitle": "On track before deadline", "accent": "#0284C7"},
        {"label": "Resolved Within SLA", "value": summary["resolved_within_count"], "subtitle": "Closed/resolved on time", "accent": "#059669"},
        {"label": "Resolved After SLA", "value": summary["resolved_after_count"], "subtitle": "Historical SLA breaches", "accent": "#DC2626"},
    ]
    render_kpi_row(cards, columns_per_row=3)

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(chart_sla_status_donut(df), width="stretch")
    with c2:
        st.plotly_chart(chart_priority_sla_bar(summary["priority_breakdown"]), width="stretch")

    st.subheader("Priority-wise SLA Performance Table")
    pb_display = summary["priority_breakdown"].rename(
        columns={
            "priority": "Priority",
            "total": "Total",
            "compliant": "Compliant",
            "breached": "Breached",
            "approaching": "Approaching",
            "compliance_pct": "Compliance (%)",
            "avg_elapsed_hours": "Avg Elapsed (hrs)",
        }
    )
    st.dataframe(pb_display, width="stretch", hide_index=True)

    tab_overdue, tab_approaching, tab_all_breaches = st.tabs(
        ["Active Overdue Tickets", "Approaching Deadline", "All Breached (Active + Historical)"]
    )

    with tab_overdue:
        overdue_df = df[df["is_overdue"] == True].sort_values("remaining_hours", ascending=True)
        render_incident_table(overdue_df, height=340)

    with tab_approaching:
        app_df = df[df["sla_status"] == "Approaching Deadline"].sort_values("remaining_hours", ascending=True)
        render_incident_table(app_df, height=340)

    with tab_all_breaches:
        br_df = df[df["is_breached"] == True].sort_values("elapsed_hours", ascending=False)
        render_incident_table(br_df, height=340)
