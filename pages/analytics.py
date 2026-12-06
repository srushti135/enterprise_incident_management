"""Page 7: Advanced KPI Analytics."""

from __future__ import annotations

from typing import Dict

import plotly.express as px
import streamlit as st

from components.charts import (
    CHART_LAYOUT,
    chart_category_breakdown,
    chart_day_hour_heatmap,
    chart_monthly_trends,
    chart_priority_distribution,
    chart_sla_compliance_trend,
)
from components.metric_cards import render_kpi_row
from components.sidebar import render_page_header
from components.tables import render_empty_state
from modules.analytics import KPI_DEFINITIONS, AnalyticsEngine
from modules.employee_management import EmployeeManagementService
from modules.incident_management import IncidentManagementService
from utils.date_utils import format_duration_hours


def render_analytics_page(services: Dict[str, object]) -> None:
    render_page_header(
        "Advanced KPI Analytics",
        "Genuine data-driven ITIL service metrics computed from live SQLite records with transparent calculation formulas.",
    )

    inc_svc: IncidentManagementService = services["incidents"]
    emp_svc: EmployeeManagementService = services["employees"]

    df = inc_svc.list_incidents()
    if df.empty:
        render_empty_state("No Data for Analytics", "Create or seed incidents to inspect KPI analytics.")
        return

    kpis = AnalyticsEngine.compute_kpis(df)
    monthly_df = AnalyticsEngine.monthly_trends(df)
    cat_df = AnalyticsEngine.category_analysis(df)
    heatmap_df = AnalyticsEngine.day_hour_heatmap(df)
    prio_status_df = AnalyticsEngine.priority_status_matrix(df)
    team_df = emp_svc.get_team_performance_df(incidents_df=df)

    growth_str = f"{kpis['monthly_growth_pct']:+.1f}%" if kpis["monthly_growth_pct"] is not None else "N/A (<2 months)"
    mtta_str = format_duration_hours(kpis["mtta_hours"])
    mtta_sub = f"Based on {kpis['mtta_sample_count']} acknowledged tickets" if kpis["mtta_hours"] is not None else "No acknowledgement timestamps"

    cards = [
        {"label": "1. Mean Time to Resolve (MTTR)", "value": format_duration_hours(kpis["mttr_hours"]), "subtitle": "Resolved & closed tickets", "accent": "#0284C7"},
        {"label": "2. Mean Time to Acknowledge (MTTA)", "value": mtta_str, "subtitle": mtta_sub, "accent": "#06B6D4"},
        {"label": "3. SLA Compliance Rate", "value": f"{kpis['sla_compliance_rate']:.2f}%", "subtitle": "Within SLA / resolved on time", "accent": "#10B981"},
        {"label": "4. Incident Resolution Rate", "value": f"{kpis['resolution_rate']:.2f}%", "subtitle": f"{kpis['resolved_incidents'] + kpis['closed_incidents']} of {kpis['total_incidents']} resolved", "accent": "#059669"},
        {"label": "5. Reopened Incident Rate", "value": f"{kpis['reopened_rate']:.2f}%", "subtitle": f"{kpis['reopened_count']} reopened tickets", "accent": "#F59E0B"},
        {"label": "6. Open Incident Backlog", "value": kpis["open_backlog"], "subtitle": "Open + In Progress + Pending", "accent": "#3B82F6"},
        {"label": "7. Avg Backlog Ticket Age", "value": format_duration_hours(kpis["avg_ticket_age_hours"]), "subtitle": "Mean age of active tickets", "accent": "#8B5CF6"},
        {"label": "8. Monthly Incident Growth", "value": growth_str, "subtitle": "Month-over-month volume delta", "accent": "#EF4444"},
    ]
    render_kpi_row(cards, columns_per_row=4)

    with st.expander("KPI Definitions & Mathematical Formulas", expanded=False):
        for key, meta in KPI_DEFINITIONS.items():
            st.markdown(f"- **{meta['name']}**: `{meta['formula']}` â€” {meta['description']}")

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(chart_monthly_trends(monthly_df), width="stretch")
    with c2:
        st.plotly_chart(chart_sla_compliance_trend(monthly_df), width="stretch")

    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(chart_priority_distribution(df), width="stretch")
    with c4:
        st.plotly_chart(chart_category_breakdown(cat_df), width="stretch")

    c5, c6 = st.columns(2)
    with c5:
        st.plotly_chart(chart_day_hour_heatmap(heatmap_df), width="stretch")
    with c6:
        if not team_df.empty and team_df["avg_resolution_hours"].notna().any():
            fig_mttr = px.bar(
                team_df.dropna(subset=["avg_resolution_hours"]),
                x="support_team",
                y="avg_resolution_hours",
                color="sla_compliance_pct",
                color_continuous_scale="Teal",
                text="avg_resolution_hours",
                title="Team Average Resolution Time (Hours)",
            )
            fig_mttr.update_traces(texttemplate="%{text:.1f}h", textposition="outside")
            fig_mttr.update_layout(**CHART_LAYOUT, xaxis_title="Support Team", yaxis_title="Avg MTTR (hrs)")
            st.plotly_chart(fig_mttr, width="stretch")

    st.subheader("Priority vs Status Cross-Tabulation")
    st.dataframe(prio_status_df, width="stretch")
