"""Page 1: Executive Overview Dashboard."""

from __future__ import annotations

from datetime import date, timedelta
from typing import Dict

import pandas as pd
import streamlit as st

from components.charts import (
    chart_category_breakdown,
    chart_monthly_trends,
    chart_priority_distribution,
    chart_sla_compliance_trend,
    chart_status_distribution,
    chart_team_workload,
)
from components.metric_cards import render_kpi_row
from components.sidebar import render_page_header
from components.tables import render_empty_state
from config import PRIORITIES
from modules.analytics import AnalyticsEngine
from modules.audit_history import AuditHistoryService
from modules.employee_management import EmployeeManagementService
from modules.incident_management import IncidentManagementService
from utils.date_utils import format_duration_hours


def render_overview_page(services: Dict[str, object]) -> None:
    render_page_header(
        "Executive Overview Dashboard",
        "Real-time enterprise IT service metrics, SLA compliance health, workload distribution, and recent audit activity.",
    )

    inc_svc: IncidentManagementService = services["incidents"]
    emp_svc: EmployeeManagementService = services["employees"]
    audit_svc: AuditHistoryService = services["audit"]

    all_df = inc_svc.list_incidents()
    depts = emp_svc.list_departments()
    dept_map = {d["name"]: d["id"] for d in depts}

    # Global Dashboard Filters
    with st.expander("Dashboard Filters", expanded=True):
        f1, f2, f3, f4 = st.columns([1.2, 1.2, 1.4, 1.4])
        if not all_df.empty:
            min_dt = pd.to_datetime(all_df["created_at"], errors="coerce").min().date()
            max_dt = pd.to_datetime(all_df["created_at"], errors="coerce").max().date()
        else:
            max_dt = date.today()
            min_dt = max_dt - timedelta(days=180)

        with f1:
            start_d = st.date_input("Start Date", value=min_dt, key="ov_start")
        with f2:
            end_d = st.date_input("End Date", value=max_dt, key="ov_end")
        with f3:
            sel_priorities = st.multiselect("Priority", PRIORITIES, default=PRIORITIES, key="ov_prio")
        with f4:
            sel_depts = st.multiselect("Department", list(dept_map.keys()), default=list(dept_map.keys()), key="ov_dept")

    dept_ids = [dept_map[name] for name in sel_depts] if sel_depts else None
    df = inc_svc.list_incidents(
        priorities=sel_priorities or None,
        department_ids=dept_ids,
        start_date=str(start_d),
        end_date=str(end_d),
    )

    if df.empty:
        render_empty_state("No Incidents in Selected Range", "Broaden the date, priority, or department filters to display analytics.")
        return

    kpis = AnalyticsEngine.compute_kpis(df)
    monthly_df = AnalyticsEngine.monthly_trends(df)
    cat_df = AnalyticsEngine.category_analysis(df)
    team_df = emp_svc.get_team_performance_df(incidents_df=df)

    # 8 Required KPI Cards
    cards = [
        {"label": "Total Incidents", "value": kpis["total_incidents"], "subtitle": f"Backlog: {kpis['open_backlog']} active", "accent": "#0284C7"},
        {"label": "Open Incidents", "value": kpis["open_incidents"], "subtitle": f"Pending: {kpis['pending_incidents']}", "accent": "#3B82F6"},
        {"label": "In Progress", "value": kpis["in_progress_incidents"], "subtitle": "Actively worked by engineers", "accent": "#06B6D4"},
        {"label": "Resolved Incidents", "value": kpis["resolved_incidents"], "subtitle": f"Resolution Rate: {kpis['resolution_rate']:.1f}%", "accent": "#10B981"},
        {"label": "Closed Incidents", "value": kpis["closed_incidents"], "subtitle": "Verified & closed", "accent": "#64748B"},
        {"label": "Critical Incidents", "value": kpis["critical_incidents"], "subtitle": f"{kpis['priority_distribution']['Critical']['pct']:.1f}% of volume", "accent": "#EF4444"},
        {"label": "SLA Compliance", "value": f"{kpis['sla_compliance_rate']:.1f}%", "subtitle": "Target benchmark: 90.0%", "accent": "#059669"},
        {"label": "Avg Resolution (MTTR)", "value": format_duration_hours(kpis["mttr_hours"]), "subtitle": "Across resolved & closed tickets", "accent": "#0EA5E9"},
    ]
    render_kpi_row(cards, columns_per_row=4)

    # Row 1 Charts: Priority & Status
    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(chart_priority_distribution(df), width="stretch")
    with c2:
        st.plotly_chart(chart_status_distribution(df), width="stretch")

    # Row 2 Charts: Monthly Incident Trends & SLA Compliance Trends
    c3, c4 = st.columns(2)
    with c3:
        st.plotly_chart(chart_monthly_trends(monthly_df), width="stretch")
    with c4:
        st.plotly_chart(chart_sla_compliance_trend(monthly_df), width="stretch")

    # Row 3 Charts: Category Analysis & Team Workload
    c5, c6 = st.columns(2)
    with c5:
        st.plotly_chart(chart_category_breakdown(cat_df), width="stretch")
    with c6:
        if not team_df.empty:
            st.plotly_chart(chart_team_workload(team_df), width="stretch")

    # Recent Incident Activity
    st.subheader("Recent Incident Activity")
    recent = audit_svc.get_recent_activity(limit=10)
    if recent:
        rec_df = pd.DataFrame(recent)[["created_at", "incident_code", "action", "previous_value", "new_value", "performed_by", "details"]]
        rec_df.columns = ["Timestamp", "Incident ID", "Action", "Previous", "New", "Performed By", "Details"]
        st.dataframe(rec_df, width="stretch", hide_index=True, height=300)
    else:
        render_empty_state("No Recent Activity", "Activity entries will appear here as tickets are created or updated.")
