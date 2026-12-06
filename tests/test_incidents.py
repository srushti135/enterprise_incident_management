"""Automated unit tests for Incident Management CRUD, validation, comments, and audit trail."""

from __future__ import annotations

import pytest

from database.db_manager import DatabaseManager
from modules.audit_history import AuditHistoryService
from modules.employee_management import EmployeeManagementService
from modules.incident_management import IncidentManagementService


@pytest.fixture()
def temp_services(tmp_path):
    db = DatabaseManager(db_path=tmp_path / "test_incidents.db")
    db.initialize_database(seed_if_empty=False)
    emp_svc = EmployeeManagementService(db)
    depts = emp_svc.list_departments()
    emp = emp_svc.create_employee(
        name="Test Engineer",
        email="test.eng@example.com",
        department_id=depts[0]["id"],
        designation="Senior Analyst",
        support_team="Network Ops L2",
    )
    inc_svc = IncidentManagementService(db)
    audit_svc = AuditHistoryService(db)
    return db, inc_svc, emp_svc, audit_svc, emp


def test_create_incident_and_persistence(temp_services):
    db, inc_svc, _, audit_svc, emp = temp_services
    created = inc_svc.create_incident(
        title="Core Switch Packet Loss",
        description="Core distribution switch experiencing 15% packet loss on uplink interface.",
        category="Network & Connectivity",
        priority="Critical",
        status="Open",
        reporter_name="Nikhil Rao",
        assigned_employee_id=emp["id"],
        performed_by="Nikhil Rao",
    )
    assert created["incident_code"].startswith("INC-")
    assert created["priority"] == "Critical"
    assert created["employee_name"] == "Test Engineer"
    assert created["due_at"] > created["created_at"]

    # Verify persistence via fresh read & audit log
    fetched = inc_svc.get_incident_by_id(created["id"])
    assert fetched is not None
    assert fetched["title"] == "Core Switch Packet Loss"
    hist = audit_svc.get_history(incident_id=created["id"])
    assert any(h["action"] == "CREATED" for h in hist)


def test_incident_validation_rejects_invalid_inputs(temp_services):
    _, inc_svc, _, _, _ = temp_services
    with pytest.raises(ValueError):
        inc_svc.create_incident(
            title="Bad",
            description="Too short",
            category="Network & Connectivity",
            priority="Critical",
            status="Open",
            reporter_name="A",
        )


def test_update_reopen_and_delete_incident(temp_services):
    _, inc_svc, _, audit_svc, emp = temp_services
    ticket = inc_svc.create_incident(
        title="ERP API Gateway Timeout",
        description="Finance microservice returning 504 gateway timeout during invoice posting.",
        category="Software & Applications",
        priority="High",
        status="Open",
        reporter_name="Pooja Agarwal",
    )

    updated = inc_svc.update_incident(
        incident_id=ticket["id"],
        priority="Critical",
        status="Resolved",
        assigned_employee_id=emp["id"],
        resolution_notes="Restarted upstream worker pool and verified latency < 120ms.",
        performed_by="Test Engineer",
    )
    assert updated["priority"] == "Critical"
    assert updated["status"] == "Resolved"
    assert updated["resolved_at"] is not None

    # Reopen should increment reopen_count
    reopened = inc_svc.update_incident(
        incident_id=ticket["id"],
        status="In Progress",
        performed_by="Pooja Agarwal",
    )
    assert reopened["reopen_count"] == 1
    assert reopened["resolved_at"] is None

    # Comments
    inc_svc.add_comment(ticket["id"], "Test Engineer", "Investigating intermittent spikes.", is_internal=True)
    comments = inc_svc.get_comments(ticket["id"])
    assert len(comments) == 1

    # Delete preserves DELETED audit log entry
    code = inc_svc.delete_incident(ticket["id"], performed_by="Admin")
    assert code == ticket["incident_code"]
    assert inc_svc.get_incident_by_id(ticket["id"]) is None
    del_logs = audit_svc.get_history(incident_code=code, action="DELETED")
    assert len(del_logs) == 1
