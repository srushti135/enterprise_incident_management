# Enterprise Incident Management and SLA Analytics System

A full-stack, production-structured **IT Service Management (ITSM)** and **Service Level Agreement (SLA) Analytics** platform built with **Python, Streamlit, SQLite, Plotly, Scikit-Learn, ReportLab, and OpenPyXL**.

> Developed as a final-year **B.Tech Computer Science Engineering (Artificial Intelligence & Machine Learning)** internship project.

---

## Key Features

1. **Executive Overview Dashboard**: Live KPI cards, priority/status breakdowns, monthly incident and SLA compliance trends, category analysis, team workload distribution, global filters, and recent activity feed.
2. **Complete Incident Management (CRUD)**: Auto-generated ticket IDs (`INC-YYYY-XXXX`), detailed ticket inspector, inline editing, employee reassignment, work notes/comments, search, multi-filter, sorting, and confirmation-gated deletion.
3. **Real-Time SLA Monitoring Engine**: Configurable priority resolution targets (demo defaults: Critical 4h, High 8h, Medium 24h, Low 72h), automated `due_at` calculation, elapsed-hour tracking, warning threshold detection (`Approaching Deadline`), active overdue flags, and compliance breakdown.
4. **Employee & Team Management**: Add/edit support engineers, monitor active backlog vs resolved output, compute engineer MTTR, and compare support team SLA performance.
5. **Advanced KPI Analytics**: Genuine SQLite-derived ITIL KPIs — MTTR, MTTA (from acknowledgement timestamps), SLA Compliance Rate, Resolution Rate, Reopened Rate, Open Backlog, Avg Ticket Age, Priority Distribution, Monthly Growth, and Day/Hour heatmaps.
6. **Intelligent Incident Analysis (NLP & ML)**:
   - TF-IDF + Logistic Regression / Random Forest auto-categorization with honest k-fold cross-validation accuracy.
   - Daily incident volume spike detection via Z-score anomaly analysis.
   - Repeated incident pattern mining via TF-IDF cosine similarity.
   - Exploratory K-Means topic clustering and pattern-driven operational recommendations.
7. **Automated Report Generation & Power BI Exports**:
   - Executive PDF reports (**ReportLab**).
   - Multi-sheet styled Excel workbooks (**OpenPyXL**).
   - Filtered/All/Breached CSV exports + Power BI star-schema CSVs (`incidents_fact.csv`, `employees_dim.csv`, `departments_dim.csv`, `sla_rules_dim.csv`).
8. **Persistent Activity History & Settings**: Full SQLite audit trail (`incident_history`), configurable SLA targets, and one-click synthetic demo dataset reset/reload.

---

## Project Structure

```text
enterprise_incident_management/
├── app.py
├── config.py
├── requirements.txt
├── README.md
├── database/
│   ├── db_manager.py
│   ├── models.py
│   └── schema.sql
├── modules/
│   ├── analytics.py
│   ├── audit_history.py
│   ├── employee_management.py
│   ├── incident_management.py
│   ├── intelligent_analysis.py
│   ├── reporting.py
│   └── sla_engine.py
├── pages/
│   ├── about.py
│   ├── analytics.py
│   ├── create_incident.py
│   ├── employees.py
│   ├── history.py
│   ├── incidents.py
│   ├── intelligent_analysis.py
│   ├── overview.py
│   ├── reports.py
│   ├── settings.py
│   ├── sla_monitoring.py
│   └── team_performance.py
├── components/
│   ├── charts.py
│   ├── metric_cards.py
│   ├── sidebar.py
│   └── tables.py
├── utils/
│   ├── date_utils.py
│   ├── export_utils.py
│   └── validators.py
├── data/
│   └── sample_incidents.csv
├── docs/
│   ├── ACADEMIC_PROJECT_REPORT.md
│   ├── POWER_BI_GUIDE.md
│   ├── PRESENTATION_OUTLINE.md
│   └── USER_MANUAL.md
├── reports/
└── tests/
    ├── test_analytics.py
    ├── test_incidents.py
    └── test_sla.py
```

---

## Installation & Quick Start

1. **Navigate to the project directory**:
   ```bash
   cd enterprise_incident_management
   ```

2. **Create and activate a virtual environment**:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .\.venv\Scripts\Activate.ps1
   # Linux/macOS:
   source .venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Run automated tests**:
   ```bash
   pytest -v
   ```

5. **Launch the application**:
   ```bash
   streamlit run app.py
   ```

On first startup, the SQLite database (`database/itsm_enterprise.db`) is initialized automatically and populated with **140 labeled synthetic sample incidents** and **12 synthetic support engineers** across 5 IT departments. Existing records persist safely across restarts.

---

## Documentation

- [Power BI Implementation Guide](docs/POWER_BI_GUIDE.md)
- [User Manual & Installation Guide](docs/USER_MANUAL.md)
- [Academic Project Report](docs/ACADEMIC_PROJECT_REPORT.md)
- [Presentation Outline](docs/PRESENTATION_OUTLINE.md)
