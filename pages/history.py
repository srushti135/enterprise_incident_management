"""Page 10: Activity History and Persistent Audit Log."""

from __future__ import annotations

from typing import Dict

import pandas as pd
import streamlit as st

from components.sidebar import render_page_header
from components.tables import render_empty_state
from modules.audit_history import AuditHistoryService
from utils.export_utils import dataframe_to_csv_bytes


def render_history_page(services: Dict[str, object]) -> None:
    render_page_header(
        "Activity History & Audit Log",
        "Immutable SQLite audit trail recording incident creation, status transitions, priority changes, reassignments, resolutions, and deletions.",
    )

    audit_svc: AuditHistoryService = services["audit"]

    actions = ["All"] + audit_svc.get_distinct_actions()
    f1, f2, f3 = st.columns([2, 1.2, 1])
    with f1:
        search = st.text_input("Search Audit Log (Incident ID, Details, Actor)", placeholder="e.g. INC-2026, Aarav, RESOLVED...")
    with f2:
        sel_action = st.selectbox("Action Type", actions)
    with f3:
        limit = st.number_input("Max Rows", min_value=25, max_value=2000, value=300, step=50)

    rows = audit_svc.get_history(action=sel_action, search=search, limit=int(limit))
    if not rows:
        render_empty_state("No Audit Entries Match", "Adjust filters or perform ticket operations to populate audit records.")
        return

    df = pd.DataFrame(rows)[
        ["created_at", "incident_code", "action", "field_name", "previous_value", "new_value", "performed_by", "details"]
    ]
    df.columns = ["Timestamp", "Incident ID", "Action", "Field", "Previous Value", "New Value", "Performed By", "Details"]

    c_info, c_dl = st.columns([3, 1])
    c_info.caption(f"Displaying **{len(df)}** audit trail entries.")
    c_dl.download_button(
        "Export Audit Log (CSV)",
        data=dataframe_to_csv_bytes(df),
        file_name="incident_audit_log.csv",
        mime="text/csv",
        width="stretch",
    )

    st.dataframe(df, width="stretch", hide_index=True, height=500)
