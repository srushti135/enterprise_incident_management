"""Page 5: Employee Management."""

from __future__ import annotations

from typing import Dict

import pandas as pd
import streamlit as st

from components.charts import chart_employee_workload
from components.metric_cards import render_kpi_row
from components.sidebar import render_page_header
from components.tables import render_empty_state
from modules.employee_management import EmployeeManagementService
from modules.incident_management import IncidentManagementService
from utils.date_utils import format_duration_hours


def render_employees_page(services: Dict[str, object]) -> None:
    render_page_header(
        "Employee Management",
        "Manage IT support engineers, monitor individual ticket workloads, track resolved outputs, and balance pending queues.",
    )

    emp_svc: EmployeeManagementService = services["employees"]
    inc_svc: IncidentManagementService = services["incidents"]

    df_inc = inc_svc.list_incidents()
    emp_perf = emp_svc.get_employee_performance_df(incidents_df=df_inc)
    depts = emp_svc.list_departments()
    dept_map = {d["name"]: int(d["id"]) for d in depts}

    if not emp_perf.empty:
        active_cnt = int((emp_perf["active_status"] == "Active").sum())
        total_backlog = int(emp_perf["active_workload"].sum())
        total_resolved = int(emp_perf["resolved_tickets"].sum())
        valid_res = emp_perf["avg_resolution_hours"].dropna()
        avg_res = float(valid_res.mean()) if not valid_res.empty else None
        render_kpi_row(
            [
                {"label": "Total Engineers", "value": len(emp_perf), "subtitle": f"Active: {active_cnt}", "accent": "#0284C7"},
                {"label": "Assigned Active Backlog", "value": total_backlog, "subtitle": "Pending across engineers", "accent": "#F59E0B"},
                {"label": "Resolved by Engineers", "value": total_resolved, "subtitle": "Completed tickets", "accent": "#10B981"},
                {"label": "Mean Engineer Resolution", "value": format_duration_hours(avg_res), "subtitle": "Average across active staff", "accent": "#06B6D4"},
            ]
        )

    tab_dir, tab_add, tab_edit, tab_assign = st.tabs(
        ["Directory & Workloads", "Add Employee", "Edit Employee", "Quick Assign Incident"]
    )

    with tab_dir:
        if emp_perf.empty:
            render_empty_state("No Employees Found", "Add support staff in the 'Add Employee' tab.")
        else:
            st.plotly_chart(chart_employee_workload(emp_perf), width="stretch")
            display_df = emp_perf.rename(
                columns={
                    "employee_code": "Employee ID",
                    "employee_name": "Name",
                    "email": "Email",
                    "department_name": "Department",
                    "designation": "Designation",
                    "support_team": "Support Team",
                    "active_status": "Status",
                    "total_assigned": "Assigned",
                    "active_workload": "Pending",
                    "resolved_tickets": "Resolved",
                    "breached_tickets": "Breached",
                    "sla_compliance_pct": "SLA %",
                    "avg_resolution_hours": "Avg Res (hrs)",
                }
            )
            st.dataframe(
                display_df.drop(columns=["employee_id"], errors="ignore"),
                width="stretch",
                hide_index=True,
            )

    with tab_add:
        with st.form("add_employee_form", clear_on_submit=True):
            c1, c2 = st.columns(2)
            with c1:
                name = st.text_input("Full Name *")
                email = st.text_input("Corporate Email *")
                designation = st.text_input("Designation *", placeholder="e.g., L2 Network Specialist")
            with c2:
                dept_name = st.selectbox("Department *", list(dept_map.keys()))
                support_team = st.text_input("Support Team *", placeholder="e.g., Network Ops L2")
                active = st.checkbox("Active Status", value=True)
            if st.form_submit_button("Add Employee", type="primary"):
                try:
                    created = emp_svc.create_employee(
                        name=name,
                        email=email,
                        department_id=dept_map[dept_name],
                        designation=designation,
                        support_team=support_team,
                        active_status=1 if active else 0,
                    )
                    st.success(f"Employee **{created['name']}** ({created['employee_code']}) added.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Could not add employee: {exc}")

    with tab_edit:
        emps = emp_svc.list_employees(active_only=False)
        if not emps:
            st.info("No employees available to edit.")
        else:
            emp_choice_map = {f"{e['employee_code']} â€” {e['name']} ({e['support_team']})": e for e in emps}
            sel_lbl = st.selectbox("Select Employee to Edit", list(emp_choice_map.keys()))
            target = emp_choice_map[sel_lbl]
            dept_names = list(dept_map.keys())
            d_idx = dept_names.index(target["department_name"]) if target["department_name"] in dept_names else 0

            with st.form("edit_employee_form"):
                c1, c2 = st.columns(2)
                with c1:
                    u_name = st.text_input("Full Name", value=target["name"])
                    u_email = st.text_input("Corporate Email", value=target["email"])
                    u_desig = st.text_input("Designation", value=target["designation"])
                with c2:
                    u_dept = st.selectbox("Department", dept_names, index=d_idx)
                    u_team = st.text_input("Support Team", value=target["support_team"])
                    u_active = st.checkbox("Active Status", value=(target["active_status"] == 1))
                if st.form_submit_button("Save Employee Profile", type="primary"):
                    try:
                        emp_svc.update_employee(
                            employee_id=int(target["id"]),
                            name=u_name,
                            email=u_email,
                            department_id=dept_map[u_dept],
                            designation=u_desig,
                            support_team=u_team,
                            active_status=1 if u_active else 0,
                        )
                        st.success(f"Updated profile for **{u_name}**.")
                        st.rerun()
                    except Exception as exc:
                        st.error(f"Update failed: {exc}")

    with tab_assign:
        active_inc = df_inc[df_inc["status"].isin(["Open", "In Progress", "Pending"])] if not df_inc.empty else pd.DataFrame()
        active_emps = emp_svc.list_employees(active_only=True)
        if active_inc.empty or not active_emps:
            st.info("Need at least one active incident and one active employee to assign.")
        else:
            inc_opts = {
                f"{r['incident_code']} â€” {r['title']} [{r['priority']}] (Current: {r.get('employee_name') or 'Unassigned'})": int(r["id"])
                for _, r in active_inc.iterrows()
            }
            emp_opts = {f"{e['name']} ({e['support_team']})": int(e["id"]) for e in active_emps}
            with st.form("quick_assign_form"):
                sel_inc = st.selectbox("Select Active Incident", list(inc_opts.keys()))
                sel_emp = st.selectbox("Assign to Engineer", list(emp_opts.keys()))
                actor = st.text_input("Assigned By", value="Team Lead")
                if st.form_submit_button("Assign Incident", type="primary"):
                    try:
                        inc_svc.update_incident(
                            incident_id=inc_opts[sel_inc],
                            assigned_employee_id=emp_opts[sel_emp],
                            performed_by=actor or "Team Lead",
                        )
                        st.success("Incident reassigned successfully.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
