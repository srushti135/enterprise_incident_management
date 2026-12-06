"""Export helpers for clean CSV serialization and Power BI-ready schemas."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Optional

import pandas as pd

POWERBI_INCIDENT_COLUMNS = [
    "incident_id",
    "incident_code",
    "title",
    "category",
    "priority",
    "status",
    "reporter_name",
    "assigned_employee_id",
    "assigned_employee",
    "assigned_department_id",
    "assigned_department",
    "support_team",
    "created_at",
    "created_date",
    "created_month",
    "acknowledged_at",
    "due_at",
    "resolved_at",
    "closed_at",
    "resolution_hours",
    "acknowledgement_hours",
    "elapsed_hours",
    "sla_target_hours",
    "sla_status",
    "sla_compliant",
    "reopen_count",
    "is_synthetic",
]


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize a DataFrame to UTF-8 BOM CSV bytes for Excel & Power BI compatibility."""
    if df is None or df.empty:
        return b""
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    return buf.getvalue().encode("utf-8-sig")


def prepare_powerbi_incidents_df(df: pd.DataFrame) -> pd.DataFrame:
    """Normalize column names and date dimensions for Power BI consumption."""
    if df is None or df.empty:
        return pd.DataFrame(columns=POWERBI_INCIDENT_COLUMNS)
    out = df.copy()
    if "id" in out.columns and "incident_id" not in out.columns:
        out = out.rename(columns={"id": "incident_id"})
    if "employee_name" in out.columns and "assigned_employee" not in out.columns:
        out = out.rename(columns={"employee_name": "assigned_employee"})
    if "department_name" in out.columns and "assigned_department" not in out.columns:
        out = out.rename(columns={"department_name": "assigned_department"})

    if "created_at" in out.columns:
        dt_series = pd.to_datetime(out["created_at"], errors="coerce")
        out["created_date"] = dt_series.dt.strftime("%Y-%m-%d").fillna("")
        out["created_month"] = dt_series.dt.strftime("%Y-%m").fillna("")
    else:
        out["created_date"] = ""
        out["created_month"] = ""

    available = [col for col in POWERBI_INCIDENT_COLUMNS if col in out.columns]
    return out[available]


def save_csv_file(df: pd.DataFrame, path: Path) -> Path:
    """Write a DataFrame cleanly to disk as CSV."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False, encoding="utf-8-sig")
    return path
