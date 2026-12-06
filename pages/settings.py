"""Page 11: Settings and Configuration."""

from __future__ import annotations

from typing import Dict

import streamlit as st

from components.sidebar import render_page_header
from config import PRIORITIES
from database.db_manager import DatabaseManager
from modules.sla_engine import SLAEngine
from utils.date_utils import now_utc_str


def render_settings_page(services: Dict[str, object]) -> None:
    render_page_header(
        "Settings and Configuration",
        "Configure SLA resolution targets, warning thresholds, organization branding, and synthetic demo dataset management.",
    )

    db: DatabaseManager = services["db"]
    sla_engine: SLAEngine = services["sla"]
    settings: Dict[str, str] = services["settings"]

    tab_sla, tab_app, tab_demo = st.tabs(["SLA Target Rules", "Application Preferences", "Demo Data & Database"])

    with tab_sla:
        st.info(
            "These SLA target hours are **configurable example values** for demonstration (default: Critical 4h, High 8h, Medium 24h, Low 72h). "
            "Changes immediately recalculate due-date evaluation across the SLA Monitoring Engine."
        )
        rules = sla_engine.get_sla_rules()
        for prio in PRIORITIES:
            r = rules.get(prio, {"target_hours": 24.0, "warning_threshold_pct": 75.0, "business_hours_only": 0})
            with st.form(f"sla_rule_form_{prio}"):
                c1, c2, c3, c4 = st.columns([1.2, 1.2, 1.2, 1.0])
                c1.markdown(f"**{prio} Priority**")
                target_h = c2.number_input(
                    "Target Hours",
                    min_value=0.5,
                    max_value=720.0,
                    value=float(r["target_hours"]),
                    step=0.5,
                    key=f"target_{prio}",
                )
                warn_pct = c3.number_input(
                    "Warning Threshold (%)",
                    min_value=10.0,
                    max_value=99.0,
                    value=float(r["warning_threshold_pct"]),
                    step=5.0,
                    key=f"warn_{prio}",
                )
                saved = c4.form_submit_button("Update Rule", width="stretch")
                if saved:
                    try:
                        sla_engine.update_sla_rule(prio, target_h, warn_pct)
                        st.success(f"Updated {prio} SLA rule to {target_h:.1f} hrs (warning at {warn_pct:.0f}%).")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))

    with tab_app:
        with st.form("app_settings_form"):
            org_name = st.text_input("Organization Name", value=settings.get("organization_name", "Agnirva Enterprise IT Operations"))
            show_banner = st.checkbox(
                "Show Synthetic Demo Data Indicator in Sidebar",
                value=(settings.get("demo_data_banner", "true").lower() == "true"),
            )
            sla_mode = st.selectbox(
                "SLA Calculation Mode",
                ["elapsed_hours"],
                help="Initial release uses elapsed wall-clock hours; schema supports future business_hours calendar extension.",
            )
            if st.form_submit_button("Save Preferences", type="primary"):
                now = now_utc_str()
                with db.transaction() as conn:
                    conn.execute(
                        "INSERT OR REPLACE INTO application_settings (setting_key, setting_value, description, updated_at) VALUES (?, ?, ?, ?)",
                        ("organization_name", org_name.strip() or "Agnirva Enterprise IT Operations", "Organization name", now),
                    )
                    conn.execute(
                        "INSERT OR REPLACE INTO application_settings (setting_key, setting_value, description, updated_at) VALUES (?, ?, ?, ?)",
                        ("demo_data_banner", "true" if show_banner else "false", "Show synthetic data banner", now),
                    )
                    conn.execute(
                        "INSERT OR REPLACE INTO application_settings (setting_key, setting_value, description, updated_at) VALUES (?, ?, ?, ?)",
                        ("sla_mode", sla_mode, "SLA calculation mode", now),
                    )
                st.success("Application preferences saved.")
                st.rerun()

    with tab_demo:
        counts = {
            "Incidents": db.execute_one("SELECT COUNT(*) AS c FROM incidents")["c"],
            "Employees": db.execute_one("SELECT COUNT(*) AS c FROM employees")["c"],
            "Departments": db.execute_one("SELECT COUNT(*) AS c FROM departments")["c"],
            "Audit History Entries": db.execute_one("SELECT COUNT(*) AS c FROM incident_history")["c"],
        }
        st.write("**Current SQLite Database Record Counts:**", counts)
        st.caption(f"Database file: `{db.db_path}`")

        st.warning(
            "Resetting demo data replaces all current incidents, employees, comments, and audit history "
            "with a fresh synthetic dataset (140 realistic sample incidents + 12 support engineers)."
        )
        num_seed = st.number_input("Synthetic Incident Count to Seed", min_value=100, max_value=500, value=140, step=20)
        confirm_reset = st.checkbox("I confirm resetting and reloading the synthetic demonstration dataset")
        if st.button("Reset & Reload Demo Data", type="secondary", disabled=not confirm_reset):
            created = db.reset_demo_data(num_incidents=int(num_seed))
            st.success(f"Database reset complete. Loaded {created} synthetic sample incidents and refreshed sample_incidents.csv.")
            st.rerun()
