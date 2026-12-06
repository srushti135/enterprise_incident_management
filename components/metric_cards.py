"""Reusable KPI metric cards and HTML badge components."""

from __future__ import annotations

import html
from typing import Any, Dict, List, Optional

import streamlit as st


def render_kpi_row(cards: List[Dict[str, Any]], columns_per_row: int = 4) -> None:
    """Render a responsive grid of crisp enterprise KPI cards."""
    if not cards:
        return
    for i in range(0, len(cards), columns_per_row):
        batch = cards[i : i + columns_per_row]
        cols = st.columns(len(batch))
        for col, card in zip(cols, batch):
            accent = card.get("accent", "#0284C7")
            label = html.escape(str(card.get("label", "")))
            value = html.escape(str(card.get("value", "—")))
            subtitle = card.get("subtitle")
            sub_html = f'<div class="kpi-sub">{html.escape(str(subtitle))}</div>' if subtitle else ""
            with col:
                st.markdown(
                    f"""
                    <div class="kpi-card" style="border-top: 3px solid {accent};">
                        <div class="kpi-label">{label}</div>
                        <div class="kpi-value">{value}</div>
                        {sub_html}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        st.markdown("<div style='height:0.65rem;'></div>", unsafe_allow_html=True)


def badge_html(label: str, variant: str = "neutral") -> str:
    """Return an HTML pill badge for priority, status, or SLA indicator."""
    safe = html.escape(str(label))
    cls_map = {
        "Critical": "badge-critical",
        "Breached": "badge-critical",
        "Resolved After SLA": "badge-critical",
        "High": "badge-high",
        "Approaching Deadline": "badge-high",
        "Pending": "badge-high",
        "Medium": "badge-medium",
        "Open": "badge-medium",
        "In Progress": "badge-medium",
        "Low": "badge-low",
        "Within SLA": "badge-low",
        "Resolved Within SLA": "badge-low",
        "Resolved": "badge-low",
        "Closed": "badge-neutral",
    }
    css_cls = cls_map.get(label, f"badge-{variant}")
    return f'<span class="badge {css_cls}">{safe}</span>'
