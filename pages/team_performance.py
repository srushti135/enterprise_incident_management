"""Page 6: Team Performance Comparison."""

from __future__ import annotations

from typing import Dict

import plotly.express as px
import streamlit as st

from components.charts import CHART_LAYOUT, chart_team_workload
from components.metric_cards import render_kpi_row
from components.sidebar import render_page_header
from components.tables import render_empty_state
from modules.employee_management import EmployeeManagementService
from modules.incident_management import IncidentManagementService
from utils.date_utils import format_duration_hours


def render_team_performance_page(services: Dict[str, object]) -> None:
    render_page_header(
        "Team Performance",
        "Compare support team capacity, active backlog, SLA compliance percentage, and average resolution efficiency.",
    )

    emp_svc: EmployeeManagementService = services["employees"]
    inc_svc: IncidentManagementService = services["incidents"]

    df = inc_svc.list_incidents()
    team_df = emp_svc.get_team_performance_df(incidents_df=df)

    if team_df.empty:
        render_empty_state("No Team Metrics Available", "Add employees and incidents to analyze support team performance.")
        return

    top_sla = team_df.sort_values("sla_compliance_pct", ascending=False).iloc[0]
    busiest = team_df.sort_values("active_backlog", ascending=False).iloc[0]
    valid_mttr = team_df.dropna(subset=["avg_resolution_hours"])
    fastest = valid_mttr.sort_values("avg_resolution_hours", ascending=True).iloc[0] if not valid_mttr.empty else None

    render_kpi_row(
        [
            {"label": "Support Teams", "value": len(team_df), "subtitle": f"{int(team_df['active_engineers'].sum())} active engineers", "accent": "#0284C7"},
            {"label": "Top SLA Team", "value": top_sla["support_team"], "subtitle": f"{top_sla['sla_compliance_pct']:.1f}% SLA compliance", "accent": "#10B981"},
            {"label": "Highest Backlog", "value": busiest["support_team"], "subtitle": f"{int(busiest['active_backlog'])} active tickets", "accent": "#F59E0B"},
            {
                "label": "Fastest Resolution",
                "value": fastest["support_team"] if fastest is not None else "â€”",
                "subtitle": format_duration_hours(fastest["avg_resolution_hours"]) if fastest is not None else "No resolved tickets",
                "accent": "#06B6D4",
            },
        ]
    )

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(chart_team_workload(team_df), width="stretch")
    with c2:
        fig_sla = px.bar(
            team_df.sort_values("sla_compliance_pct", ascending=True),
            x="sla_compliance_pct",
            y="support_team",
            orientation="h",
            text="sla_compliance_pct",
            color="sla_compliance_pct",
            color_continuous_scale="Blues",
            title="Team SLA Compliance Comparison (%)",
        )
        fig_sla.update_traces(texttemplate="%{text:.1f}%", textposition="outside")
        fig_sla.update_layout(**CHART_LAYOUT, xaxis=dict(range=[0, 110], title="SLA Compliance (%)"), yaxis_title="")
        st.plotly_chart(fig_sla, width="stretch")

    st.subheader("Team Performance Matrix")
    display_team = team_df.rename(
        columns={
            "support_team": "Support Team",
            "active_engineers": "Active Engineers",
            "total_incidents": "Total Incidents",
            "active_backlog": "Active Backlog",
            "resolved_incidents": "Resolved/Closed",
            "breached_incidents": "SLA Breached",
            "sla_compliance_pct": "SLA Compliance (%)",
            "avg_resolution_hours": "Avg Resolution (hrs)",
        }
    )
    st.dataframe(display_team, width="stretch", hide_index=True)
