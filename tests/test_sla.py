"""Automated unit tests for SLA deadline calculation, breach detection, and status classification."""

from __future__ import annotations

from datetime import datetime, timedelta

import pytest

from database.db_manager import DatabaseManager
from modules.sla_engine import SLAEngine
from utils.date_utils import ISO_FORMAT


@pytest.fixture()
def sla_engine(tmp_path):
    db = DatabaseManager(db_path=tmp_path / "test_sla.db")
    db.initialize_database(seed_if_empty=False)
    return SLAEngine(db)


def test_sla_due_date_calculation(sla_engine):
    created = "2026-10-01 10:00:00"
    assert sla_engine.calculate_due_date(created, "Critical") == "2026-10-01 14:00:00"
    assert sla_engine.calculate_due_date(created, "High") == "2026-10-01 18:00:00"
    assert sla_engine.calculate_due_date(created, "Medium") == "2026-10-02 10:00:00"
    assert sla_engine.calculate_due_date(created, "Low") == "2026-10-04 10:00:00"


def test_sla_breach_and_approaching_detection(sla_engine):
    base = datetime(2026, 10, 1, 10, 0, 0)

    # Critical (4h target, warn at 75% = 3h)
    within_inc = {
        "priority": "Critical",
        "status": "Open",
        "created_at": base.strftime(ISO_FORMAT),
        "due_at": (base + timedelta(hours=4)).strftime(ISO_FORMAT),
    }
    res_within = sla_engine.evaluate_incident_sla(within_inc, reference_time=base + timedelta(hours=1))
    assert res_within["sla_status"] == "Within SLA"
    assert res_within["is_breached"] is False

    res_approaching = sla_engine.evaluate_incident_sla(within_inc, reference_time=base + timedelta(hours=3, minutes=15))
    assert res_approaching["sla_status"] == "Approaching Deadline"
    assert res_approaching["is_overdue"] is False

    res_breached = sla_engine.evaluate_incident_sla(within_inc, reference_time=base + timedelta(hours=5))
    assert res_breached["sla_status"] == "Breached"
    assert res_breached["is_breached"] is True
    assert res_breached["is_overdue"] is True


def test_sla_resolved_status_evaluation(sla_engine):
    base = datetime(2026, 10, 1, 10, 0, 0)
    due = (base + timedelta(hours=8)).strftime(ISO_FORMAT)

    resolved_ok = {
        "priority": "High",
        "status": "Resolved",
        "created_at": base.strftime(ISO_FORMAT),
        "due_at": due,
        "resolved_at": (base + timedelta(hours=6)).strftime(ISO_FORMAT),
    }
    r1 = sla_engine.evaluate_incident_sla(resolved_ok)
    assert r1["sla_status"] == "Resolved Within SLA"
    assert r1["sla_compliant"] is True
    assert r1["resolution_hours"] == 6.0

    resolved_late = {
        "priority": "High",
        "status": "Closed",
        "created_at": base.strftime(ISO_FORMAT),
        "due_at": due,
        "resolved_at": (base + timedelta(hours=10)).strftime(ISO_FORMAT),
    }
    r2 = sla_engine.evaluate_incident_sla(resolved_late)
    assert r2["sla_status"] == "Resolved After SLA"
    assert r2["sla_compliant"] is False
    assert r2["is_breached"] is True
