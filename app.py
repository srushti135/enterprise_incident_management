"""Main Streamlit entry point for the Enterprise Incident Management and SLA Analytics System."""

from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from components.sidebar import inject_enterprise_css, render_sidebar
from config import ACTIVE_STATUSES, APP_TITLE
from database.db_manager import DatabaseManager
from modules.audit_history import AuditHistoryService
from modules.employee_management import EmployeeManagementService
from modules.incident_management import IncidentManagementService
from modules.intelligent_analysis import IntelligentIncidentAnalyzer
from modules.reporting import ReportingService
from modules.sla_engine import SLAEngine
from pages.about import render_about_page
from pages.analytics import render_analytics_page
from pages.create_incident import render_create_incident_page
from pages.employees import render_employees_page
from pages.history import render_history_page
from pages.incidents import render_incidents_page
from pages.intelligent_analysis import render_intelligent_analysis_page
from pages.overview import render_overview_page
from pages.reports import render_reports_page
from pages.settings import render_settings_page
from pages.sla_monitoring import render_sla_monitoring_page
from pages.team_performance import render_team_performance_page


@st.cache_resource
def get_database_manager() -> DatabaseManager:
    """Initialize SQLite schema and seed initial demo data only if database is empty."""
    db = DatabaseManager()
    db.initialize_database(seed_if_empty=True)
    return db


def load_settings_map(db: DatabaseManager) -> dict[str, str]:
    rows = db.execute_query("SELECT setting_key, setting_value FROM application_settings")
    return {r["setting_key"]: r["setting_value"] for r in rows}


def main() -> None:
    st.set_page_config(
        page_title=APP_TITLE,
        page_icon="🛡️",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_enterprise_css()

    db = get_database_manager()
    settings = load_settings_map(db)

    services = {
        "db": db,
        "incidents": IncidentManagementService(db),
        "sla": SLAEngine(db),
        "employees": EmployeeManagementService(db),
        "ai": IntelligentIncidentAnalyzer(),
        "reports": ReportingService(db),
        "audit": AuditHistoryService(db),
        "settings": settings,
    }

    # Quick queue pulse for sidebar
    all_df = services["incidents"].list_incidents()
    if all_df.empty:
        quick_stats = {"total": 0, "backlog": 0, "overdue": 0, "sla_pct": 100.0}
    else:
        sla_summary = services["sla"].get_sla_summary(all_df)
        quick_stats = {
            "total": len(all_df),
            "backlog": int(all_df["status"].isin(ACTIVE_STATUSES).sum()),
            "overdue": sla_summary["active_breached_count"],
            "sla_pct": sla_summary["compliance_pct"],
        }

    org_name = settings.get("organization_name", "Agnirva Enterprise IT Operations")
    show_banner = settings.get("demo_data_banner", "true").lower() == "true"
    selected_page = render_sidebar(quick_stats=quick_stats, org_name=org_name, show_demo_banner=show_banner)

    route_map = {
        "Executive Overview": render_overview_page,
        "Incident Management": render_incidents_page,
        "Create New Incident": render_create_incident_page,
        "SLA Monitoring": render_sla_monitoring_page,
        "Employee Management": render_employees_page,
        "Team Performance": render_team_performance_page,
        "KPI Analytics": render_analytics_page,
        "Intelligent Incident Analysis": render_intelligent_analysis_page,
        "Reports and Exports": render_reports_page,
        "Activity History": render_history_page,
        "Settings and Configuration": render_settings_page,
        "About Project": render_about_page,
    }

    page_fn = route_map.get(selected_page, render_overview_page)
    page_fn(services)


if __name__ == "__main__":
    main()
