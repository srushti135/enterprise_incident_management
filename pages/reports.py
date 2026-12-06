"""Page 9: Automated Reports and Exports (PDF, Excel, CSV, and Power BI Bundle)."""

from __future__ import annotations

from datetime import datetime
from typing import Dict

import streamlit as st

from components.sidebar import render_page_header
from components.tables import render_empty_state
from config import PRIORITIES, STATUSES
from modules.analytics import AnalyticsEngine
from modules.employee_management import EmployeeManagementService
from modules.incident_management import IncidentManagementService
from modules.reporting import ReportingService
from modules.sla_engine import SLAEngine
from utils.export_utils import dataframe_to_csv_bytes, prepare_powerbi_incidents_df


def render_reports_page(services: Dict[str, object]) -> None:
    render_page_header(
        "Reports and Exports",
        "Generate executive PDF reports, multi-sheet Excel workbooks, CSV extracts, and Power BI-ready star-schema datasets.",
    )

    inc_svc: IncidentManagementService = services["incidents"]
    emp_svc: EmployeeManagementService = services["employees"]
    sla_engine: SLAEngine = services["sla"]
    rep_svc: ReportingService = services["reports"]
    settings: Dict[str, str] = services["settings"]

    all_df = inc_svc.list_incidents()
    if all_df.empty:
        render_empty_state("No Records to Export", "Create incidents or load demo data before generating reports.")
        return

    with st.expander("Optional Scope Filter for Filtered Exports & Reports", expanded=True):
        c1, c2 = st.columns(2)
        with c1:
            sel_prio = st.multiselect("Filter by Priority", PRIORITIES, default=PRIORITIES, key="rep_prio")
        with c2:
            sel_stat = st.multiselect("Filter by Status", STATUSES, default=STATUSES, key="rep_stat")

    filtered_df = inc_svc.list_incidents(priorities=sel_prio or None, statuses=sel_stat or None)
    kpis = AnalyticsEngine.compute_kpis(filtered_df)
    sla_summary = sla_engine.get_sla_summary(filtered_df)
    emp_df = emp_svc.get_employee_performance_df(incidents_df=filtered_df)
    team_df = emp_svc.get_team_performance_df(incidents_df=filtered_df)
    monthly_df = AnalyticsEngine.monthly_trends(filtered_df)

    st.caption(f"Report scope: **{len(filtered_df)}** of **{len(all_df)}** total incidents.")

    col_pdf, col_xlsx = st.columns(2)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")

    with col_pdf:
        st.markdown(
            """
            <div class="surface-card">
                <h3 style="margin-top:0; font-size:1.05rem;">Executive PDF Report (ReportLab)</h3>
                <p style="font-size:0.86rem; color:#475569;">
                    Includes Executive Summary, Total Incident Statistics, SLA Compliance Summary,
                    Priority Analysis, Team Performance, Overdue Incident List, and Monthly Trends.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        pdf_bytes = rep_svc.generate_pdf_report(
            df=filtered_df,
            kpis=kpis,
            sla_summary=sla_summary,
            team_df=team_df,
            monthly_df=monthly_df,
            organization_name=settings.get("organization_name", "Agnirva Enterprise IT Operations"),
            output_path=rep_svc.default_report_path(f"executive_incident_report_{stamp}.pdf"),
        )
        st.download_button(
            label="Download Executive PDF Report",
            data=pdf_bytes,
            file_name=f"executive_incident_report_{stamp}.pdf",
            mime="application/pdf",
            type="primary",
            width="stretch",
        )

    with col_xlsx:
        st.markdown(
            """
            <div class="surface-card">
                <h3 style="margin-top:0; font-size:1.05rem;">Enterprise Excel Workbook (OpenPyXL)</h3>
                <p style="font-size:0.86rem; color:#475569;">
                    Multi-sheet workbook containing Incident Register, SLA Analysis, Employee Performance,
                    KPI Summary, and Team Performance worksheets.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
        xlsx_bytes = rep_svc.generate_excel_report(
            df=filtered_df,
            kpis=kpis,
            sla_summary=sla_summary,
            emp_df=emp_df,
            team_df=team_df,
            output_path=rep_svc.default_report_path(f"incident_analytics_workbook_{stamp}.xlsx"),
        )
        st.download_button(
            label="Download Multi-Sheet Excel (.xlsx)",
            data=xlsx_bytes,
            file_name=f"incident_analytics_workbook_{stamp}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            type="primary",
            width="stretch",
        )

    st.markdown("---")
    st.subheader("CSV Data Extracts")
    b1, b2, b3 = st.columns(3)

    with b1:
        st.download_button(
            "Download All Incidents (CSV)",
            data=dataframe_to_csv_bytes(prepare_powerbi_incidents_df(all_df)),
            file_name="all_incidents.csv",
            mime="text/csv",
            width="stretch",
        )
    with b2:
        st.download_button(
            "Download Filtered Incidents (CSV)",
            data=dataframe_to_csv_bytes(prepare_powerbi_incidents_df(filtered_df)),
            file_name="filtered_incidents.csv",
            mime="text/csv",
            width="stretch",
        )
    with b3:
        breached_df = filtered_df[filtered_df["is_breached"] == True] if not filtered_df.empty else filtered_df
        st.download_button(
            f"Download SLA Breach Records ({len(breached_df)})",
            data=dataframe_to_csv_bytes(prepare_powerbi_incidents_df(breached_df)),
            file_name="sla_breach_records.csv",
            mime="text/csv",
            width="stretch",
        )

    st.markdown("---")
    st.subheader("Power BI Star-Schema CSV Exports")
    st.caption("Normalized fact and dimension tables with consistent keys and ISO date fields for Power BI Desktop import.")
    pbi_bundle = rep_svc.export_powerbi_bundle(all_df)
    p1, p2, p3, p4 = st.columns(4)
    p1.download_button("incidents_fact.csv", pbi_bundle["incidents_fact.csv"], "incidents_fact.csv", "text/csv", width="stretch")
    p2.download_button("employees_dim.csv", pbi_bundle["employees_dim.csv"], "employees_dim.csv", "text/csv", width="stretch")
    p3.download_button("departments_dim.csv", pbi_bundle["departments_dim.csv"], "departments_dim.csv", "text/csv", width="stretch")
    p4.download_button("sla_rules_dim.csv", pbi_bundle["sla_rules_dim.csv"], "sla_rules_dim.csv", "text/csv", width="stretch")
