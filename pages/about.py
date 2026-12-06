"""Page 12: About Project."""

from __future__ import annotations

from typing import Dict

import streamlit as st

from components.sidebar import render_page_header
from config import APP_TITLE, APP_VERSION


def render_about_page(services: Dict[str, object]) -> None:
    render_page_header(
        "About Project",
        "Final-Year B.Tech CSE (Artificial Intelligence & Machine Learning) Internship Project Documentation Summary.",
    )

    st.markdown(
        f"""
        <div class="surface-card">
            <h3 style="margin-top:0; color:#0F172A;">{APP_TITLE} (v{APP_VERSION})</h3>
            <p style="color:#334155; font-size:0.93rem;">
                An enterprise-grade IT Service Management (ITSM) and Service Level Agreement (SLA) analytics platform
                built with Python, Streamlit, SQLite, Plotly, Scikit-Learn, ReportLab, and OpenPyXL.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns(2)
    with c1:
        st.markdown(
            """
            <div class="surface-card">
                <h4 style="margin-top:0; color:#0369A1;">Core Platform Capabilities</h4>
                <ul style="font-size:0.9rem; color:#334155; line-height:1.6;">
                    <li><strong>Full Incident Lifecycle CRUD:</strong> Auto-generated ticket codes, priority/status workflows, work notes, comments, and confirmation-gated deletion.</li>
                    <li><strong>Real-Time SLA Engine:</strong> Configurable priority resolution targets, elapsed-hour tracking, warning thresholds, and overdue detection.</li>
                    <li><strong>Employee & Team Performance:</strong> Active backlog balancing, resolution rates, and department/team comparisons.</li>
                    <li><strong>Applied NLP & ML Analytics:</strong> TF-IDF incident categorization, K-Means exploratory clustering, Z-score spike detection, and cosine-similarity recurring ticket mining.</li>
                    <li><strong>Automated Reporting & Power BI:</strong> ReportLab PDF executive summaries, OpenPyXL multi-sheet workbooks, and normalized star-schema CSVs.</li>
                    <li><strong>Persistent Audit Trail:</strong> Complete historical log of every creation, edit, priority change, reassignment, and closure.</li>
                </ul>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with c2:
        st.markdown(
            """
            <div class="surface-card">
                <h4 style="margin-top:0; color:#0369A1;">Technology Stack & Architecture</h4>
                <ul style="font-size:0.9rem; color:#334155; line-height:1.6;">
                    <li><strong>Presentation Layer:</strong> Streamlit + Custom Enterprise CSS + Plotly Interactive Visualizations.</li>
                    <li><strong>Business Services:</strong> Modular Python services for Incident Management, SLA Engine, Employee Management, KPI Analytics, AI/ML, Reporting, and Audit Logging.</li>
                    <li><strong>Persistence Layer:</strong> Normalized 8-table relational SQLite schema with foreign keys, check constraints, indexes, and atomic transactions.</li>
                    <li><strong>BI Integration:</strong> Star-schema CSV exports (<code>incidents_fact.csv</code>, <code>employees_dim.csv</code>, <code>departments_dim.csv</code>, <code>sla_rules_dim.csv</code>) with Power BI DAX implementation guide.</li>
                </ul>
                <p style="font-size:0.84rem; color:#64748B; margin-bottom:0;">
                    <strong>Data Disclosure:</strong> Pre-loaded demonstration records are clearly marked as synthetic sample data (<code>is_synthetic = 1</code>). All user-created incidents and edits persist across restarts in SQLite.
                </p>
            </div>
            """,
            unsafe_allow_html=True,
        )
