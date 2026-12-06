"""Automated unit tests for KPI calculations, intelligent analysis, CSV export, PDF, and Excel reports."""

from __future__ import annotations

import pytest

from database.db_manager import DatabaseManager
from modules.analytics import AnalyticsEngine
from modules.employee_management import EmployeeManagementService
from modules.incident_management import IncidentManagementService
from modules.intelligent_analysis import IntelligentIncidentAnalyzer
from modules.reporting import ReportingService
from modules.sla_engine import SLAEngine
from utils.export_utils import dataframe_to_csv_bytes, prepare_powerbi_incidents_df


@pytest.fixture()
def seeded_env(tmp_path):
    db = DatabaseManager(db_path=tmp_path / "test_analytics.db")
    db.initialize_database(seed_if_empty=True)
    inc_svc = IncidentManagementService(db)
    emp_svc = EmployeeManagementService(db)
    sla_engine = SLAEngine(db)
    rep_svc = ReportingService(db)
    ai = IntelligentIncidentAnalyzer()
    return db, inc_svc, emp_svc, sla_engine, rep_svc, ai


def test_kpi_calculations_match_seeded_data(seeded_env):
    _, inc_svc, _, _, _, _ = seeded_env
    df = inc_svc.list_incidents()
    assert len(df) >= 100

    kpis = AnalyticsEngine.compute_kpis(df)
    assert kpis["total_incidents"] == len(df)
    assert 0.0 <= kpis["sla_compliance_rate"] <= 100.0
    assert 0.0 <= kpis["resolution_rate"] <= 100.0
    assert kpis["mttr_hours"] is not None and kpis["mttr_hours"] > 0
    assert kpis["mtta_hours"] is not None and kpis["mtta_hours"] > 0
    assert kpis["open_backlog"] == (
        kpis["open_incidents"] + kpis["in_progress_incidents"] + kpis["pending_incidents"]
    )


def test_csv_pdf_and_excel_exports(seeded_env, tmp_path):
    _, inc_svc, emp_svc, sla_engine, rep_svc, _ = seeded_env
    df = inc_svc.list_incidents()
    kpis = AnalyticsEngine.compute_kpis(df)
    sla_summary = sla_engine.get_sla_summary(df)
    emp_df = emp_svc.get_employee_performance_df(incidents_df=df)
    team_df = emp_svc.get_team_performance_df(incidents_df=df)
    monthly_df = AnalyticsEngine.monthly_trends(df)

    # CSV export
    pbi_df = prepare_powerbi_incidents_df(df)
    csv_bytes = dataframe_to_csv_bytes(pbi_df)
    assert len(csv_bytes) > 500
    assert b"incident_code" in csv_bytes

    # PDF export
    pdf_path = tmp_path / "report.pdf"
    pdf_bytes = rep_svc.generate_pdf_report(
        df=df, kpis=kpis, sla_summary=sla_summary, team_df=team_df, monthly_df=monthly_df, output_path=pdf_path
    )
    assert pdf_bytes.startswith(b"%PDF")
    assert pdf_path.exists() and pdf_path.stat().st_size > 2000

    # Excel export
    xlsx_path = tmp_path / "report.xlsx"
    xlsx_bytes = rep_svc.generate_excel_report(
        df=df, kpis=kpis, sla_summary=sla_summary, emp_df=emp_df, team_df=team_df, output_path=xlsx_path
    )
    assert xlsx_bytes[:2] == b"PK"
    assert xlsx_path.exists() and xlsx_path.stat().st_size > 2000


def test_intelligent_analysis_modules(seeded_env):
    _, inc_svc, _, _, _, ai = seeded_env
    df = inc_svc.list_incidents()

    clf_bundle = ai.train_category_classifier(df)
    assert clf_bundle["ready"] is True
    pred = ai.predict_category(clf_bundle, "VPN tunnel disconnecting and DNS query timeout for remote users")
    assert pred["ok"] is True
    assert pred["predicted_category"]

    spikes = ai.detect_volume_spikes(df)
    assert spikes["ready"] is True

    clusters = ai.cluster_incidents(df, n_clusters=4)
    assert clusters["ready"] is True
    assert len(clusters["summary_df"]) == 4

    recs = ai.generate_recommendations(df)
    assert len(recs) >= 1
