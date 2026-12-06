"""Sidebar navigation and global enterprise UI styling."""

from __future__ import annotations

from typing import Dict

import streamlit as st

from config import APP_SHORT_NAME, APP_VERSION

PAGES = [
    "Executive Overview",
    "Incident Management",
    "Create New Incident",
    "SLA Monitoring",
    "Employee Management",
    "Team Performance",
    "KPI Analytics",
    "Intelligent Incident Analysis",
    "Reports and Exports",
    "Activity History",
    "Settings and Configuration",
    "About Project",
]

PAGE_ICONS = {
    "Executive Overview": "📊",
    "Incident Management": "🎫",
    "Create New Incident": "➕",
    "SLA Monitoring": "⏱️",
    "Employee Management": "👥",
    "Team Performance": "🏆",
    "KPI Analytics": "📈",
    "Intelligent Incident Analysis": "🧠",
    "Reports and Exports": "📄",
    "Activity History": "🕒",
    "Settings and Configuration": "⚙️",
    "About Project": "ℹ️",
}


def inject_enterprise_css() -> None:
    """Inject consistent, clean ServiceNow/Jira-inspired enterprise CSS."""
    st.markdown(
        """
        <style>
        /* Main application canvas */
        .stApp {
            background-color: #F4F6F9;
            color: #0F172A;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        }

        /* Sidebar dark navy enterprise theme */
        section[data-testid="stSidebar"] {
            background-color: #0F172A;
            border-right: 1px solid #1E293B;
        }
        section[data-testid="stSidebar"] * {
            color: #E2E8F0;
        }
        section[data-testid="stSidebar"] .stRadio > div {
            gap: 0.2rem;
        }
        section[data-testid="stSidebar"] .stRadio label {
            background-color: transparent;
            padding: 0.45rem 0.7rem;
            border-radius: 6px;
            transition: background-color 0.15s ease;
            font-size: 0.90rem;
            font-weight: 500;
        }
        section[data-testid="stSidebar"] .stRadio label:hover {
            background-color: #1E293B;
        }

        /* Page header banner */
        .enterprise-header {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-left: 4px solid #0284C7;
            border-radius: 8px;
            padding: 1rem 1.25rem;
            margin-bottom: 1rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        .enterprise-header h1 {
            margin: 0;
            font-size: 1.45rem;
            font-weight: 700;
            color: #0F172A;
            letter-spacing: -0.01em;
        }
        .enterprise-header p {
            margin: 0.25rem 0 0 0;
            font-size: 0.88rem;
            color: #475569;
        }

        /* KPI Metric Card */
        .kpi-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 8px;
            padding: 0.95rem 1.05rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
            height: 100%;
        }
        .kpi-label {
            font-size: 0.76rem;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
            color: #64748B;
            margin-bottom: 0.35rem;
        }
        .kpi-value {
            font-size: 1.65rem;
            font-weight: 700;
            color: #0F172A;
            line-height: 1.15;
        }
        .kpi-sub {
            font-size: 0.78rem;
            color: #475569;
            margin-top: 0.35rem;
        }

        /* Surface panel */
        .surface-card {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 8px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.85rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        }

        /* Status & priority badges */
        .badge {
            display: inline-block;
            padding: 0.18rem 0.55rem;
            border-radius: 9999px;
            font-size: 0.74rem;
            font-weight: 600;
            line-height: 1.3;
        }
        .badge-critical { background: #FEE2E2; color: #991B1B; border: 1px solid #FCA5A5; }
        .badge-high { background: #FFEDD5; color: #9A3412; border: 1px solid #FDBA74; }
        .badge-medium { background: #E0F2FE; color: #075985; border: 1px solid #7DD3FC; }
        .badge-low { background: #D1FAE5; color: #065F46; border: 1px solid #6EE7B7; }
        .badge-neutral { background: #F1F5F9; color: #334155; border: 1px solid #CBD5E1; }

        /* Synthetic data banner */
        .demo-pill {
            background: rgba(6, 182, 212, 0.14);
            border: 1px solid rgba(6, 182, 212, 0.45);
            color: #67E8F9;
            border-radius: 6px;
            padding: 0.45rem 0.65rem;
            font-size: 0.76rem;
            margin-top: 0.5rem;
            margin-bottom: 0.75rem;
        }

        /* Hide default Streamlit footer */
        footer { visibility: hidden; }
        .block-container {
            padding-top: 1.35rem;
            padding-bottom: 2rem;
            max-width: 1440px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar(quick_stats: Dict[str, int | float], org_name: str, show_demo_banner: bool = True) -> str:
    """Render enterprise sidebar navigation and live system status summary."""
    with st.sidebar:
        st.markdown(
            f"""
            <div style="padding: 0.25rem 0 0.65rem 0; border-bottom: 1px solid #1E293B;">
                <div style="font-size: 1.18rem; font-weight: 700; color: #38BDF8; letter-spacing: 0.01em;">
                    🛡️ {APP_SHORT_NAME}
                </div>
                <div style="font-size: 0.76rem; color: #94A3B8; margin-top: 2px;">
                    {org_name}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if show_demo_banner:
            st.markdown(
                """
                <div class="demo-pill">
                    <strong>Demo Mode Active:</strong> Seeded records are labeled synthetic sample data. Live edits persist in SQLite.
                </div>
                """,
                unsafe_allow_html=True,
            )

        if "nav_page" not in st.session_state:
            st.session_state["nav_page"] = PAGES[0]

        current_index = PAGES.index(st.session_state["nav_page"]) if st.session_state["nav_page"] in PAGES else 0
        selected = st.radio(
            "Navigation",
            PAGES,
            index=current_index,
            format_func=lambda p: f"{PAGE_ICONS.get(p, '•')}  {p}",
            label_visibility="collapsed",
        )
        st.session_state["nav_page"] = selected

        st.markdown("---")
        st.markdown(
            f"""
            <div style="background:#1E293B; border-radius:8px; padding:0.75rem; font-size:0.8rem;">
                <div style="color:#94A3B8; font-weight:600; text-transform:uppercase; font-size:0.7rem; margin-bottom:6px;">
                    Live Queue Pulse
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                    <span>Total Tickets</span>
                    <strong>{quick_stats.get('total', 0)}</strong>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                    <span>Active Backlog</span>
                    <strong style="color:#38BDF8;">{quick_stats.get('backlog', 0)}</strong>
                </div>
                <div style="display:flex; justify-content:space-between; margin-bottom:4px;">
                    <span>Active Overdue</span>
                    <strong style="color:#F87171;">{quick_stats.get('overdue', 0)}</strong>
                </div>
                <div style="display:flex; justify-content:space-between;">
                    <span>SLA Compliance</span>
                    <strong style="color:#34D399;">{quick_stats.get('sla_pct', 0.0):.1f}%</strong>
                </div>
            </div>
            <div style="margin-top:0.75rem; font-size:0.72rem; color:#64748B; text-align:center;">
                v{APP_VERSION} • SQLite Persistence
            </div>
            """,
            unsafe_allow_html=True,
        )

    return selected


def render_page_header(title: str, subtitle: str) -> None:
    """Render a consistent top header card for each module page."""
    st.markdown(
        f"""
        <div class="enterprise-header">
            <h1>{title}</h1>
            <p>{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
