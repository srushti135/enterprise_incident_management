"""Page 3: Create New Incident."""

from __future__ import annotations

from datetime import datetime
from typing import Dict

import streamlit as st

from components.sidebar import render_page_header
from config import CATEGORIES, PRIORITIES, STATUSES
from modules.employee_management import EmployeeManagementService
from modules.incident_management import IncidentManagementService
from modules.intelligent_analysis import IntelligentIncidentAnalyzer
from modules.sla_engine import SLAEngine
from utils.date_utils import ISO_FORMAT


def render_create_incident_page(services: Dict[str, object]) -> None:
    render_page_header(
        "Create New Incident",
        "Log a new enterprise IT incident with automatic SLA deadline calculation, team routing, and optional NLP category suggestion.",
    )

    inc_svc: IncidentManagementService = services["incidents"]
    emp_svc: EmployeeManagementService = services["employees"]
    sla_engine: SLAEngine = services["sla"]
    analyzer: IntelligentIncidentAnalyzer = services["ai"]

    employees = emp_svc.list_employees(active_only=True)
    depts = emp_svc.list_departments()
    rules = sla_engine.get_sla_rules()

    # Optional AI Category Suggestion helper outside form
    with st.expander("Optional: AI Auto-Category Assistant (Trained on Historical Tickets)", expanded=False):
        draft_text = st.text_area(
            "Paste incident symptoms/description to get a suggested category:",
            key="ai_suggest_text",
            placeholder="e.g., Users cannot connect to corporate VPN gateway and DNS lookups time out...",
        )
        if st.button("Suggest Category"):
            all_df = inc_svc.list_incidents()
            bundle = analyzer.train_category_classifier(all_df, algorithm="Logistic Regression")
            pred = analyzer.predict_category(bundle, draft_text)
            if pred.get("ok"):
                st.session_state["suggested_cat"] = pred["predicted_category"]
                top_str = ", ".join(f"{c['category']} ({c['confidence_pct']}%)" for c in pred["top_candidates"][:3])
                st.success(f"Recommended Category: **{pred['predicted_category']}** â€” Top matches: {top_str}")
            else:
                st.info(pred.get("reason", "Unable to suggest category."))

    emp_options = {"Unassigned": None}
    for e in employees:
        emp_options[f"{e['name']} â€” {e['support_team']} ({e['department_name']})"] = int(e["id"])

    dept_options = {"Auto / From Employee": None}
    for d in depts:
        dept_options[d["name"]] = int(d["id"])

    default_cat = st.session_state.get("suggested_cat", CATEGORIES[0])
    cat_idx = CATEGORIES.index(default_cat) if default_cat in CATEGORIES else 0

    with st.form("create_incident_form", clear_on_submit=True):
        col_left, col_right = st.columns([1.6, 1.0])

        with col_left:
            title = st.text_input("Incident Title *", placeholder="Short summary of the IT issue (min 4 chars)")
            description = st.text_area(
                "Detailed Description *",
                height=140,
                placeholder="Include affected systems, error codes, user impact, and troubleshooting already attempted...",
            )
            reporter_name = st.text_input("Reporter Name *", placeholder="e.g., Nikhil Rao")
            resolution_notes = st.text_area("Initial Triage / Resolution Notes (Optional)", height=70)

        with col_right:
            category = st.selectbox("Category *", CATEGORIES, index=cat_idx)
            priority = st.selectbox("Priority *", PRIORITIES, index=1)
            status = st.selectbox("Initial Status", STATUSES, index=0)
            emp_lbl = st.selectbox("Assign to Employee", list(emp_options.keys()))
            dept_lbl = st.selectbox("Assigned Department", list(dept_options.keys()))

            d_col, t_col = st.columns(2)
            with d_col:
                created_date = st.date_input("Creation Date", value=datetime.now().date())
            with t_col:
                created_time = st.time_input("Creation Time", value=datetime.now().time().replace(second=0, microsecond=0))

            target_hrs = rules.get(priority, {}).get("target_hours", 24.0)
            created_dt_str = datetime.combine(created_date, created_time).strftime(ISO_FORMAT)
            preview_due = sla_engine.calculate_due_date(created_dt_str, priority, rules)
            st.info(f"**SLA Target ({priority}):** {target_hrs:.1f} hrs\n\n**Computed Due At:** {preview_due}")

        submit = st.form_submit_button("Create Incident Ticket", type="primary", width="stretch")
        if submit:
            try:
                created = inc_svc.create_incident(
                    title=title,
                    description=description,
                    category=category,
                    priority=priority,
                    status=status,
                    reporter_name=reporter_name,
                    assigned_employee_id=emp_options[emp_lbl],
                    assigned_department_id=dept_options[dept_lbl],
                    created_at=created_dt_str,
                    resolution_notes=resolution_notes,
                    performed_by=reporter_name or "Service Desk",
                )
                st.success(
                    f"Incident **{created['incident_code']}** created successfully! "
                    f"SLA Deadline: **{created['due_at']}**."
                )
            except Exception as exc:
                st.error(f"Could not create incident: {exc}")
