"""Typed data models representing core database entities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class Department:
    id: int
    name: str
    code: str
    lead_name: Optional[str]
    description: Optional[str]
    created_at: str


@dataclass
class Employee:
    id: int
    employee_code: str
    name: str
    email: str
    department_id: int
    designation: str
    support_team: str
    active_status: int
    created_at: str
    updated_at: str
    department_name: Optional[str] = None


@dataclass
class SLARule:
    id: int
    priority: str
    target_hours: float
    warning_threshold_pct: float
    business_hours_only: int
    description: Optional[str]
    updated_at: str


@dataclass
class Incident:
    id: int
    incident_code: str
    title: str
    description: str
    category: str
    priority: str
    status: str
    reporter_name: str
    assigned_employee_id: Optional[int]
    assigned_department_id: Optional[int]
    support_team: Optional[str]
    created_at: str
    acknowledged_at: Optional[str]
    due_at: str
    resolved_at: Optional[str]
    closed_at: Optional[str]
    updated_at: str
    resolution_notes: Optional[str]
    reopen_count: int
    is_synthetic: int
    employee_name: Optional[str] = None
    department_name: Optional[str] = None


@dataclass
class AuditEntry:
    id: int
    incident_id: Optional[int]
    incident_code: str
    action: str
    field_name: Optional[str]
    previous_value: Optional[str]
    new_value: Optional[str]
    details: Optional[str]
    performed_by: str
    created_at: str
