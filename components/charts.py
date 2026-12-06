"""Interactive Plotly charts with clean enterprise styling."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from config import PRIORITIES, PRIORITY_COLORS, SLA_COLORS, STATUS_COLORS, STATUSES

CHART_LAYOUT = dict(
    template="plotly_white",
    margin=dict(l=20, r=20, t=42, b=20),
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter, Segoe UI, sans-serif", size=12, color="#1E293B"),
    title_font=dict(size=14, color="#0F172A"),
)


def chart_priority_distribution(df: pd.DataFrame) -> go.Figure:
    counts = df["priority"].value_counts().reindex(PRIORITIES, fill_value=0).reset_index()
    counts.columns = ["Priority", "Count"]
    fig = px.bar(
        counts,
        x="Priority",
        y="Count",
        color="Priority",
        color_discrete_map=PRIORITY_COLORS,
        text="Count",
        title="Incidents by Priority",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(**CHART_LAYOUT, showlegend=False, yaxis_title="Tickets")
    return fig


def chart_status_distribution(df: pd.DataFrame) -> go.Figure:
    counts = df["status"].value_counts().reindex(STATUSES, fill_value=0).reset_index()
    counts.columns = ["Status", "Count"]
    fig = px.pie(
        counts,
        names="Status",
        values="Count",
        hole=0.52,
        color="Status",
        color_discrete_map=STATUS_COLORS,
        title="Incident Distribution by Status",
    )
    fig.update_traces(textinfo="percent+value")
    fig.update_layout(**CHART_LAYOUT)
    return fig


def chart_monthly_trends(monthly_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=monthly_df["month"],
            y=monthly_df["total_incidents"],
            mode="lines+markers",
            name="Total Incidents",
            line=dict(color="#0284C7", width=3),
            marker=dict(size=7),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=monthly_df["month"],
            y=monthly_df["resolved_incidents"],
            mode="lines+markers",
            name="Resolved / Closed",
            line=dict(color="#10B981", width=2.5),
            marker=dict(size=6),
        )
    )
    fig.add_trace(
        go.Bar(
            x=monthly_df["month"],
            y=monthly_df["breached_incidents"],
            name="SLA Breached",
            marker_color="rgba(239, 68, 68, 0.55)",
        )
    )
    fig.update_layout(**CHART_LAYOUT, title="Monthly Incident Volume & Resolution Trend", barmode="overlay", xaxis_title="Month", yaxis_title="Incidents")
    return fig


def chart_sla_compliance_trend(monthly_df: pd.DataFrame) -> go.Figure:
    fig = px.line(
        monthly_df,
        x="month",
        y="sla_compliance_pct",
        markers=True,
        title="Monthly SLA Compliance Rate (%)",
    )
    fig.update_traces(line=dict(color="#06B6D4", width=3), marker=dict(size=8, color="#0284C7"))
    fig.add_hline(y=90.0, line_dash="dash", line_color="#10B981", annotation_text="90% Target Benchmark")
    fig.update_layout(**CHART_LAYOUT, yaxis=dict(range=[0, 105], title="Compliance (%)"), xaxis_title="Month")
    return fig


def chart_category_breakdown(cat_df: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        cat_df.sort_values("total_incidents", ascending=True),
        x="total_incidents",
        y="category",
        orientation="h",
        color="sla_compliance_pct",
        color_continuous_scale="Teal",
        text="total_incidents",
        title="Category-wise Incident Volume & SLA Compliance",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(**CHART_LAYOUT, xaxis_title="Incidents", yaxis_title="", coloraxis_colorbar_title="SLA %")
    return fig


def chart_team_workload(team_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Active Backlog",
            x=team_df["support_team"],
            y=team_df["active_backlog"],
            marker_color="#0284C7",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Resolved / Closed",
            x=team_df["support_team"],
            y=team_df["resolved_incidents"],
            marker_color="#10B981",
        )
    )
    fig.update_layout(**CHART_LAYOUT, barmode="stack", title="Support Team Incident Workload", xaxis_title="Support Team", yaxis_title="Tickets")
    return fig


def chart_sla_status_donut(df: pd.DataFrame) -> go.Figure:
    counts = df["sla_status"].value_counts().reset_index()
    counts.columns = ["SLA Status", "Count"]
    fig = px.pie(
        counts,
        names="SLA Status",
        values="Count",
        hole=0.55,
        color="SLA Status",
        color_discrete_map=SLA_COLORS,
        title="SLA Status Breakdown",
    )
    fig.update_traces(textinfo="percent+value")
    fig.update_layout(**CHART_LAYOUT)
    return fig


def chart_priority_sla_bar(priority_breakdown_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            name="Compliant",
            x=priority_breakdown_df["priority"],
            y=priority_breakdown_df["compliant"],
            marker_color="#10B981",
        )
    )
    fig.add_trace(
        go.Bar(
            name="Breached",
            x=priority_breakdown_df["priority"],
            y=priority_breakdown_df["breached"],
            marker_color="#EF4444",
        )
    )
    fig.update_layout(**CHART_LAYOUT, barmode="group", title="Priority-wise SLA Compliance vs Breach", xaxis_title="Priority", yaxis_title="Tickets")
    return fig


def chart_day_hour_heatmap(pivot_df: pd.DataFrame) -> go.Figure:
    fig = px.imshow(
        pivot_df,
        labels=dict(x="Hour of Day (0-23)", y="Day of Week", color="Incidents"),
        color_continuous_scale="Blues",
        aspect="auto",
        title="Incident Creation Heatmap (Day vs Hour)",
    )
    fig.update_layout(**CHART_LAYOUT)
    return fig


def chart_spike_timeline(daily_df: pd.DataFrame) -> go.Figure:
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=daily_df["date"],
            y=daily_df["incident_count"],
            mode="lines+markers",
            name="Daily Incidents",
            line=dict(color="#0284C7", width=2),
            marker=dict(size=5),
        )
    )
    fig.add_trace(
        go.Scatter(
            x=daily_df["date"],
            y=daily_df["rolling_7d_avg"],
            mode="lines",
            name="7-Day Rolling Avg",
            line=dict(color="#64748B", width=2, dash="dash"),
        )
    )
    spikes = daily_df[daily_df["is_spike"]]
    if not spikes.empty:
        fig.add_trace(
            go.Scatter(
                x=spikes["date"],
                y=spikes["incident_count"],
                mode="markers",
                name="Detected Spike",
                marker=dict(color="#EF4444", size=11, symbol="diamond"),
            )
        )
    fig.update_layout(**CHART_LAYOUT, title="Daily Incident Volume & Statistical Spike Detection", xaxis_title="Date", yaxis_title="Tickets")
    return fig


def chart_employee_workload(emp_df: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        emp_df.sort_values("total_assigned", ascending=True),
        x=["active_workload", "resolved_tickets"],
        y="employee_name",
        orientation="h",
        title="Engineer Workload & Resolution Output",
        color_discrete_map={"active_workload": "#F59E0B", "resolved_tickets": "#0284C7"},
    )
    fig.update_layout(**CHART_LAYOUT, xaxis_title="Tickets", yaxis_title="", legend_title="Ticket State")
    return fig
