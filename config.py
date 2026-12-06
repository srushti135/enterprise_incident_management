"""Central configuration for the Enterprise Incident Management and SLA Analytics System."""

from __future__ import annotations

import logging
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATABASE_DIR = BASE_DIR / "database"
DATA_DIR = BASE_DIR / "data"
REPORTS_DIR = BASE_DIR / "reports"
ASSETS_DIR = BASE_DIR / "assets"

DB_PATH = DATABASE_DIR / "itsm_enterprise.db"
SCHEMA_PATH = DATABASE_DIR / "schema.sql"
SAMPLE_CSV_PATH = DATA_DIR / "sample_incidents.csv"

APP_TITLE = "Enterprise Incident Management & SLA Analytics System"
APP_SHORT_NAME = "AegisITSM"
APP_SUBTITLE = "Enterprise IT Service Management & Operational Intelligence"
APP_VERSION = "1.0.0"

PRIORITIES = ["Critical", "High", "Medium", "Low"]
STATUSES = ["Open", "In Progress", "Pending", "Resolved", "Closed"]
ACTIVE_STATUSES = ["Open", "In Progress", "Pending"]
RESOLVED_STATUSES = ["Resolved", "Closed"]

CATEGORIES = [
    "Network & Connectivity",
    "Hardware & Infrastructure",
    "Software & Applications",
    "Database & Storage",
    "Security & Access",
    "Cloud & DevOps",
    "Email & Collaboration",
    "Endpoint & Workplace",
]

# Configurable example resolution targets (demo values, not universal industry standards)
DEFAULT_SLA_RULES = {
    "Critical": {
        "target_hours": 4.0,
        "warning_threshold_pct": 75.0,
        "business_hours_only": 0,
        "description": "Configurable demo SLA target: 4 hours for Critical incidents.",
    },
    "High": {
        "target_hours": 8.0,
        "warning_threshold_pct": 75.0,
        "business_hours_only": 0,
        "description": "Configurable demo SLA target: 8 hours for High incidents.",
    },
    "Medium": {
        "target_hours": 24.0,
        "warning_threshold_pct": 75.0,
        "business_hours_only": 0,
        "description": "Configurable demo SLA target: 24 hours for Medium incidents.",
    },
    "Low": {
        "target_hours": 72.0,
        "warning_threshold_pct": 75.0,
        "business_hours_only": 0,
        "description": "Configurable demo SLA target: 72 hours for Low incidents.",
    },
}

SLA_STATUSES = [
    "Within SLA",
    "Approaching Deadline",
    "Breached",
    "Resolved Within SLA",
    "Resolved After SLA",
]

DEFAULT_DEPARTMENTS = [
    ("IT Infrastructure & Network", "INFRA", "Rajesh Kulkarni", "Core networking, servers, data center, and hardware infrastructure"),
    ("Application Support", "APPS", "Priya Nair", "Enterprise ERP, CRM, internal web portals, and business software"),
    ("Database & Cloud Engineering", "CLOUD", "Ananya Sharma", "Databases, cloud workloads, backups, and CI/CD pipelines"),
    ("Cybersecurity & IAM", "SEC", "Vikram Malhotra", "Identity access management, endpoint security, and threat response"),
    ("Service Desk & End-User Computing", "DESK", "Meera Deshmukh", "L1/L2 workplace support, email, laptops, and collaboration tools"),
]

DEFAULT_SETTINGS = {
    "sla_warning_threshold_pct": ("75.0", "Percentage of SLA target elapsed before flagging Approaching Deadline"),
    "sla_mode": ("elapsed_hours", "SLA calculation mode: elapsed_hours (extensible to business_hours)"),
    "business_hours_start": ("09:00", "Business hours start (reserved for future calendar extension)"),
    "business_hours_end": ("18:00", "Business hours end (reserved for future calendar extension)"),
    "auto_pause_on_pending": ("false", "Whether Pending status pauses SLA clock (extensible setting)"),
    "organization_name": ("Agnirva Enterprise IT Operations", "Organization name shown in reports and dashboard headers"),
    "demo_data_banner": ("true", "Show synthetic sample data indicator badge in UI"),
}

PRIORITY_COLORS = {
    "Critical": "#EF4444",
    "High": "#F97316",
    "Medium": "#0EA5E9",
    "Low": "#10B981",
}

STATUS_COLORS = {
    "Open": "#3B82F6",
    "In Progress": "#06B6D4",
    "Pending": "#F59E0B",
    "Resolved": "#10B981",
    "Closed": "#64748B",
}

SLA_COLORS = {
    "Within SLA": "#10B981",
    "Approaching Deadline": "#F59E0B",
    "Breached": "#EF4444",
    "Resolved Within SLA": "#059669",
    "Resolved After SLA": "#DC2626",
}


def ensure_directories() -> None:
    """Create required project directories if they do not already exist."""
    for path in (DATABASE_DIR, DATA_DIR, REPORTS_DIR, ASSETS_DIR):
        path.mkdir(parents=True, exist_ok=True)


def get_logger(name: str) -> logging.Logger:
    """Return a configured module logger."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
            datefmt="%Y-%m-%d %H:%M:%S",
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)
        logger.setLevel(logging.INFO)
    return logger
