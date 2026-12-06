"""Page 2: Incident Management (Search, Filter, Sort, View, Edit, Reassign, Comments, Delete)."""

from __future__ import annotations

from typing import Dict

import streamlit as st

from components.metric_cards import badge_html
from components.sidebar import render_page_header
from components.tables import render_empty_state, render_incident_table
from config import CATEGORIES, PRIORITIES, STATUSES
from modules.audit_history import AuditHistoryService
from modules.employee_management import EmployeeManagementService
from modules.incident_management import IncidentManagementService
from utils.date_utils import format_duration_hours


def render_incidents_page(services: Dict[str, object]) -> None:
    render_page_header(
        "Incident Management",
        "Search, filter, sort, inspect, update, reassign, comment on, and manage the complete IT incident lifecycle.",
    )

    inc_svc: IncidentManagementService = services["incidents"]
    emp_svc: EmployeeManagementService = services["employees"]
    audit_svc: AuditHistoryService = services["audit"]

    employees = emp_svc.list_employees(active_only=False)
    depts = emp_svc.list_departments()
    dept_map = {d["name"]: d["id"] for d in depts}

    # Filter & Sort Controls
    with st.container():
        c1, c2, c3, c4 = st.columns([2.0, 1.2, 1.2, 1.2])
        with c1:
            search_q = st.text_input("Search (ID, Title, Description, Reporter, Assignee)", placeholder="e.g. INC-2026, VPN, PostgreSQL...")
        with c2:
            prio_filter = st.multiselect("Priority", PRIORITIES, default=[])
        with c3:
            status_filter = st.multiselect("Status", STATUSES, default=[])
        with c4:
            cat_filter = st.multiselect("Category", CATEGORIES, default=[])

        s1, s2, s3 = st.columns([1.4, 1.2, 1.0])
        with s1:
            dept_filter = st.multiselect("Department", list(dept_map.keys()), default=[])
        with s2:
            sort_choice = st.selectbox("Sort By", ["created_at", "priority", "status", "due_at", "elapsed_hours"], index=0)
        with s3:
            sort_dir = st.selectbox("Order", ["Descending", "Ascending"], index=0)

    df = inc_svc.list_incidents(
        search=search_q,
        priorities=prio_filter or None,
        statuses=status_filter or None,
        categories=cat_filter or None,
        department_ids=[dept_map[d] for d in dept_filter] if dept_filter else None,
        sort_by=sort_choice,
        ascending=(sort_dir == "Ascending"),
    )

    st.caption(f"Showing **{len(df)}** incident(s)")
    render_incident_table(df, height=340)

    if df.empty:
        return

    st.markdown("---")
    st.subheader("Inspect & Manage Selected Incident")

    ticket_options = {
        f"{row['incident_code']} â€” {row['title']} [{row['priority']} | {row['status']}]": int(row["id"])
        for _, row in df.iterrows()
    }
    selected_label = st.selectbox("Select Incident Ticket", list(ticket_options.keys()), key="manage_selected_ticket")
    selected_id = ticket_options[selected_label]
    ticket = inc_svc.get_incident_by_id(selected_id)

    if not ticket:
        render_empty_state("Ticket Not Found", "The selected ticket may have been removed.")
        return

    # Ticket Metadata Summary Strip
    st.markdown(
        f"""
        <div class="surface-card">
            <div style="display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:8px;">
                <div>
                    <span style="font-size:1.1rem; font-weight:700; color:#0F172A;">{ticket['incident_code']}</span>
                    <span style="font-size:1rem; font-weight:600; color:#334155; margin-left:8px;">{ticket['title']}</span>
                </div>
                <div>
                    {badge_html(ticket['priority'])}
                    {badge_html(ticket['status'])}
                    {badge_html(ticket['sla_status'])}
                </div>
            </div>
            <div style="margin-top:0.6rem; font-size:0.84rem; color:#475569;">
                <strong>Reporter:</strong> {ticket['reporter_name']} &nbsp;|&nbsp;
                <strong>Department:</strong> {ticket.get('department_name') or 'Unassigned'} &nbsp;|&nbsp;
                <strong>Team:</strong> {ticket.get('support_team') or 'Unassigned'} &nbsp;|&nbsp;
                <strong>Created:</strong> {ticket['created_at']} &nbsp;|&nbsp;
                <strong>SLA Due:</strong> {ticket['due_at']} &nbsp;|&nbsp;
                <strong>Elapsed:</strong> {format_duration_hours(ticket['elapsed_hours'])}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    tab_edit, tab_comments, tab_history, tab_delete = st.tabs(
        ["Update & Reassign", "Work Notes & Comments", "Ticket Audit History", "Delete Ticket"]
    )

    with tab_edit:
        emp_labels = ["Unassigned"] + [f"{e['name']} ({e['support_team']})" for e in employees]
        emp_id_by_label = {"Unassigned": None}
        for e in employees:
            emp_id_by_label[f"{e['name']} ({e['support_team']})"] = int(e["id"])

        current_emp_label = "Unassigned"
        for lbl, eid in emp_id_by_label.items():
            if eid == ticket["assigned_employee_id"]:
                current_emp_label = lbl
                break

        with st.form("edit_incident_form"):
            e1, e2 = st.columns([2, 1])
            with e1:
                new_title = st.text_input("Title", value=ticket["title"])
                new_desc = st.text_area("Description", value=ticket["description"], height=110)
                new_notes = st.text_area(
                    "Resolution / Work Notes",
                    value=ticket.get("resolution_notes") or "",
                    height=85,
                    placeholder="Document root cause, troubleshooting steps, or fix verification...",
                )
            with e2:
                new_cat = st.selectbox("Category", CATEGORIES, index=CATEGORIES.index(ticket["category"]) if ticket["category"] in CATEGORIES else 0)
                new_prio = st.selectbox("Priority", PRIORITIES, index=PRIORITIES.index(ticket["priority"]))
                new_status = st.selectbox("Status", STATUSES, index=STATUSES.index(ticket["status"]))
                new_emp_lbl = st.selectbox("Assigned Employee", emp_labels, index=emp_labels.index(current_emp_label))
                actor = st.text_input("Updated By", value="IT Service Manager")

            submitted = st.form_submit_button("Save Incident Changes", type="primary", width="stretch")
            if submitted:
                try:
                    inc_svc.update_incident(
                        incident_id=selected_id,
                        title=new_title,
                        description=new_desc,
                        category=new_cat,
                        priority=new_prio,
                        status=new_status,
                        assigned_employee_id=emp_id_by_label[new_emp_lbl],
                        resolution_notes=new_notes,
                        performed_by=actor or "IT Administrator",
                    )
                    st.success(f"Incident {ticket['incident_code']} updated and logged in audit trail.")
                    st.rerun()
                except Exception as exc:
                    st.error(f"Failed to update incident: {exc}")

    with tab_comments:
        with st.form("add_comment_form"):
            c_author = st.text_input("Author Name", value=ticket.get("employee_name") or "Service Desk Analyst")
            c_text = st.text_area("Comment / Work Note", placeholder="Add troubleshooting update or customer communication...")
            c_internal = st.checkbox("Internal Engineering Note", value=True)
            if st.form_submit_button("Post Comment"):
                try:
                    inc_svc.add_comment(selected_id, c_author, c_text, is_internal=c_internal)
                    st.success("Comment added.")
                    st.rerun()
                except Exception as exc:
                    st.error(str(exc))

        comments = inc_svc.get_comments(selected_id)
        if comments:
            for cm in comments:
                tag = "Internal" if cm["is_internal"] else "Public"
                st.markdown(
                    f"""
                    <div class="surface-card" style="padding:0.75rem 1rem;">
                        <div style="font-size:0.8rem; color:#64748B;">
                            <strong>{cm['author_name']}</strong> â€¢ {cm['created_at']} â€¢ <em>{tag}</em>
                        </div>
                        <div style="margin-top:0.3rem; font-size:0.9rem; color:#0F172A;">
                            {cm['comment_text']}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.info("No comments recorded for this incident yet.")

    with tab_history:
        hist = audit_svc.get_history(incident_id=selected_id)
        if hist:
            st.dataframe(hist, width="stretch", hide_index=True)
        else:
            st.info("No audit trail entries found for this ticket.")

    with tab_delete:
        st.warning(
            f"Deleting **{ticket['incident_code']}** permanently removes the ticket record from SQLite. "
            "An audit log entry of the deletion will be preserved."
        )
        confirm_del = st.checkbox(f"I confirm permanent deletion of {ticket['incident_code']}", key="confirm_del_chk")
        del_actor = st.text_input("Deleted By", value="IT Administrator", key="del_actor")
        if st.button("Delete Incident Permanently", type="secondary", disabled=not confirm_del):
            try:
                deleted_code = inc_svc.delete_incident(selected_id, performed_by=del_actor or "IT Administrator")
                st.success(f"Incident {deleted_code} deleted.")
                st.rerun()
            except Exception as exc:
                st.error(f"Deletion failed: {exc}")
