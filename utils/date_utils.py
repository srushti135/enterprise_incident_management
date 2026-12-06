"""Date and timestamp helper utilities for consistent SLA and analytics calculations."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Optional

ISO_FORMAT = "%Y-%m-%d %H:%M:%S"


def now_utc_str() -> str:
    """Return current local-normalized naive timestamp string (YYYY-MM-DD HH:MM:SS)."""
    return datetime.now().strftime(ISO_FORMAT)


def parse_dt(value: Optional[str | datetime]) -> Optional[datetime]:
    """Parse an ISO-like or standard timestamp string into a naive datetime."""
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.replace(tzinfo=None) if value.tzinfo else value
    text = str(value).strip()
    if not text or text.lower() in {"none", "nat", "nan", "null"}:
        return None
    text = text.replace("T", " ").split(".")[0].rstrip("Z")
    for fmt in (ISO_FORMAT, "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    try:
        dt = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        return dt.replace(tzinfo=None)
    except ValueError:
        return None


def format_dt(value: Optional[str | datetime], fmt: str = "%Y-%m-%d %H:%M") -> str:
    """Format a datetime or timestamp string for UI display."""
    dt = parse_dt(value)
    return dt.strftime(fmt) if dt else "—"


def add_hours(start_dt: str | datetime, hours: float) -> str:
    """Add fractional hours to a timestamp and return standardized ISO string."""
    dt = parse_dt(start_dt)
    if dt is None:
        raise ValueError(f"Invalid start timestamp: {start_dt}")
    return (dt + timedelta(hours=float(hours))).strftime(ISO_FORMAT)


def elapsed_hours(start_dt: str | datetime, end_dt: Optional[str | datetime] = None) -> float:
    """Calculate non-negative elapsed hours between start_dt and end_dt (defaults to now)."""
    start = parse_dt(start_dt)
    if start is None:
        return 0.0
    end = parse_dt(end_dt) if end_dt is not None else datetime.now()
    if end is None:
        end = datetime.now()
    diff = (end - start).total_seconds() / 3600.0
    return round(max(0.0, diff), 2)


def format_duration_hours(hours: Optional[float]) -> str:
    """Human-readable representation of duration in hours (e.g., '3.5 hrs' or '2d 4h')."""
    if hours is None:
        return "—"
    if hours < 1.0:
        mins = int(round(hours * 60))
        return f"{mins} min"
    if hours < 48.0:
        return f"{hours:.1f} hrs"
    days = int(hours // 24)
    rem_hours = hours % 24
    return f"{days}d {rem_hours:.1f}h"
