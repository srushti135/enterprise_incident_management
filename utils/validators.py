"""Input validation helpers for incidents, employees, and configuration values."""

from __future__ import annotations

import re
from typing import Optional, Tuple

from config import CATEGORIES, PRIORITIES, STATUSES

EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


def validate_incident_payload(
    title: str,
    description: str,
    category: str,
    priority: str,
    status: str,
    reporter_name: str,
) -> Tuple[bool, str]:
    """Validate incident fields before insert or update."""
    if not title or len(title.strip()) < 4:
        return False, "Incident title must be at least 4 characters long."
    if len(title.strip()) > 200:
        return False, "Incident title must not exceed 200 characters."
    if not description or len(description.strip()) < 10:
        return False, "Detailed description must be at least 10 characters long."
    if category not in CATEGORIES:
        return False, f"Invalid category '{category}'. Must be one of {CATEGORIES}."
    if priority not in PRIORITIES:
        return False, f"Invalid priority '{priority}'. Must be one of {PRIORITIES}."
    if status not in STATUSES:
        return False, f"Invalid status '{status}'. Must be one of {STATUSES}."
    if not reporter_name or len(reporter_name.strip()) < 2:
        return False, "Reporter name is required (minimum 2 characters)."
    return True, ""


def validate_employee_payload(
    name: str,
    email: str,
    designation: str,
    support_team: str,
    department_id: Optional[int],
) -> Tuple[bool, str]:
    """Validate employee fields before insert or update."""
    if not name or len(name.strip()) < 2:
        return False, "Employee name must be at least 2 characters."
    if not email or not EMAIL_RE.match(email.strip()):
        return False, "Please enter a valid corporate email address."
    if not designation or len(designation.strip()) < 2:
        return False, "Designation is required."
    if not support_team or len(support_team.strip()) < 2:
        return False, "Support team name is required."
    if department_id is None or int(department_id) <= 0:
        return False, "A valid department must be selected."
    return True, ""


def validate_sla_rule(target_hours: float, warning_threshold_pct: float) -> Tuple[bool, str]:
    """Validate SLA rule thresholds."""
    if target_hours <= 0 or target_hours > 720:
        return False, "Target hours must be greater than 0 and at most 720 hours."
    if warning_threshold_pct <= 0 or warning_threshold_pct >= 100:
        return False, "Warning threshold percentage must be strictly between 0 and 100."
    return True, ""


def sanitize_text(value: Optional[str]) -> str:
    """Normalize whitespace and guard against None."""
    if value is None:
        return ""
    return " ".join(str(value).strip().split())
