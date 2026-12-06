# Academic Project Report

---

## 1. Title Page

- **Project Title:** Enterprise Incident Management and SLA Analytics System
- **Platform Name:** AegisITSM
- **Degree Program:** Bachelor of Technology (B.Tech) in Computer Science and Engineering (Artificial Intelligence and Machine Learning)
- **Project Category:** Final-Year Industry Internship Project
- **Technology Stack:** Python 3.12, Streamlit, SQLite3, Pandas, NumPy, Plotly, Scikit-Learn, ReportLab, OpenPyXL, Microsoft Power BI (Integration Ready)
- **Date:** December 2026

---

## 2. Abstract

Modern IT organizations manage hundreds of daily infrastructure, software, network, and security incidents across distributed support teams. Relying on ad-hoc spreadsheets or disconnected ticketing workflows leads to delayed triage, unnoticed Service Level Agreement (SLA) breaches, uneven engineer workloads, and limited visibility into recurring operational bottlenecks.

This project designs and implements a complete, full-stack **Enterprise Incident Management and SLA Analytics System** built with Python, Streamlit, and a normalized relational SQLite database. The platform supports end-to-end incident lifecycle management (creation, assignment, updates, comments, reopening, and deletion), an automated SLA calculation and breach detection engine, employee and support team performance tracking, genuine ITIL KPI analytics (MTTR, MTTA, SLA Compliance Rate, Resolution Rate, Reopened Rate, Backlog Age, Monthly Growth), applied NLP/ML intelligence (TF-IDF classification, Z-score spike detection, cosine-similarity recurring issue mining, K-Means clustering), automated PDF/Excel/CSV report generation, and persistent audit logging. Experimental verification against 140 realistic synthetic enterprise incidents demonstrates accurate SLA tracking, 96.43% 5-fold cross-validated category prediction on synthetic ticket text, and automated Power BI star-schema export readiness.

---

## 3. Introduction

IT Service Management (ITSM) provides structured processes for designing, delivering, managing, and improving IT services within an enterprise. Within ITIL (Information Technology Infrastructure Library) frameworks, **Incident Management** aims to restore normal service operation as quickly as possible and minimize adverse impact on business operations.

Central to incident management is the **Service Level Agreement (SLA)**—a formal commitment defining target resolution timeframes by severity/priority. Measuring whether support teams meet SLA commitments requires accurate timestamp tracking, real-time deadline evaluation, backlog visibility, and historical trend analysis. This project delivers a unified, responsive web application that combines transactional ticket management with operational analytics and machine learning insights.

---

## 4. Problem Statement

Traditional or fragmented incident tracking setups suffer from five major operational challenges:

1. **Lack of Automated SLA Governance:** Manual deadline tracking causes teams to miss critical response and resolution windows before escalation occurs.
2. **Data Fragmentation & Poor Persistence:** Spreadsheets lack relational integrity, foreign-key constraints, concurrency safety, and immutable change logs.
3. **Unbalanced Support Workloads:** Managers lack real-time visibility into per-engineer active backlogs and team-level MTTR disparities.
4. **Reactive Problem Management:** Repeated incidents and sudden ticket volume surges go undetected until major outages occur.
5. **Manual Executive Reporting:** Compiling monthly PDF executive briefings, Excel registers, and BI-ready datasets consumes significant engineering time.

---

## 5. Objectives

The system is designed to achieve the following functional and analytical objectives:

- Build a centralized web platform for creating, searching, filtering, sorting, assigning, updating, and deleting IT incidents with persistent SQLite storage.
- Implement a configurable SLA calculation engine supporting priority-based deadlines, elapsed-hour tracking, approaching-deadline warnings, and overdue breach detection.
- Provide employee and support team management with live workload, resolution output, and SLA compliance comparisons.
- Calculate genuine, non-fabricated organizational KPIs (MTTR, MTTA, SLA Compliance Rate, Resolution Rate, Reopened Rate, Open Backlog, Ticket Age, Monthly Growth).
- Integrate justified NLP and ML workflows for ticket categorization, anomaly spike detection, and recurring incident clustering.
- Automate executive PDF, multi-sheet Excel, CSV, and Power BI star-schema exports.
- Maintain a persistent, searchable audit trail for every ticket lifecycle action.

---

## 6. Existing System

In small-to-mid-sized IT teams without dedicated enterprise ITSM suites, incident tracking typically relies on shared spreadsheets, email threads, or basic issue trackers:

- **Limitations of Existing Approaches:**
  - No automated calculation of `due_at` timestamps or live countdowns.
  - Absence of relational links between incidents, employees, departments, and SLA rules.
  - No persistent audit trail capturing field-level `previous_value` and `new_value` transitions.
  - No built-in NLP classification or statistical spike detection.
  - Manual formatting required before importing into BI tools such as Power BI.

---

## 7. Proposed System

The proposed **Enterprise Incident Management and SLA Analytics System** addresses these gaps through a layered modular architecture:

- **Interactive Multi-Page UI (12 Dedicated Pages):** Designed with custom enterprise CSS inspired by modern ServiceNow and Jira Service Management workspaces.
- **Transactional Relational Database:** 8-table SQLite schema enforcing foreign keys, check constraints, indexes, and atomic commits/rollbacks.
- **Real-Time SLA Engine:** Dynamically computes `sla_status` (`Within SLA`, `Approaching Deadline`, `Breached`, `Resolved Within SLA`, `Resolved After SLA`) and remaining hours.
- **Applied AI/ML Analytics:** Uses Scikit-Learn pipelines trained strictly on live database records rather than hardcoded or fabricated predictions.
- **One-Click Reporting & BI Exports:** Produces formatted ReportLab PDFs, OpenPyXL multi-sheet workbooks, and Power BI CSV tables.

---

## 8. Literature and Technology Review

| Technology | Role in System | Justification |
|---|---|---|
| **Python 3.12** | Core backend & analytics runtime | Rich ecosystem for data analysis, ML, and PDF/Excel automation. |
| **Streamlit 1.68** | Interactive frontend web framework | Rapid, clean data-application delivery with stateful forms, tabs, and downloads. |
| **SQLite3** | Embedded relational database | Zero-configuration ACID transactions, foreign keys, and persistent local storage. |
| **Pandas & NumPy** | Data manipulation & vectorized math | Fast aggregation for monthly trends, heatmaps, and KPI calculations. |
| **Plotly** | Interactive data visualizations | Hover tooltips, responsive bar/line/donut charts, and Day-Hour heatmaps. |
| **Scikit-Learn** | NLP & statistical machine learning | TF-IDF vectorization, Logistic Regression, Random Forest, K-Means, cosine similarity. |
| **ReportLab & OpenPyXL** | Automated document generation | Programmatic executive PDF reports and styled multi-worksheet `.xlsx` workbooks. |

---

## 9. System Requirements

### Hardware Requirements
- Processor: Dual-core x64 CPU (2.0 GHz or higher)
- Memory (RAM): Minimum 4 GB (8 GB recommended)
- Storage: 500 MB free disk space

### Software Requirements
- Operating System: Windows 10/11, macOS, or Linux
- Python: Version 3.10 – 3.12 (`3.12.10` verified)
- Dependencies: Listed in `requirements.txt` (`streamlit`, `pandas`, `numpy`, `plotly`, `matplotlib`, `reportlab`, `openpyxl`, `scikit-learn`, `pytest`)
- Optional External BI Tool: Microsoft Power BI Desktop (for consuming exported CSV star-schema files)

---

## 10. System Architecture

The application follows a clean 4-tier modular architecture:

```text
+-------------------------------------------------------------------+
|                  PRESENTATION LAYER (Streamlit + CSS)             |
|  12 Pages: Overview | Incidents | Create | SLA | Employees | Team |
|  KPIs | Intelligent Analysis | Reports | History | Settings | About|
+---------------------------------+---------------------------------+
                                  |
+---------------------------------v---------------------------------+
|                   BUSINESS LOGIC & ANALYTICS LAYER                |
|  IncidentManagementService | SLAEngine | EmployeeManagementService |
|  AnalyticsEngine | IntelligentIncidentAnalyzer | ReportingService  |
|  AuditHistoryService                                              |
+---------------------------------+---------------------------------+
                                  |
+---------------------------------v---------------------------------+
|                 DATA ACCESS & PERSISTENCE LAYER                   |
|  DatabaseManager (SQLite3 ACID Transactions, PRAGMA foreign_keys) |
+---------------------------------+---------------------------------+
                                  |
+---------------------------------v---------------------------------+
|                   RELATIONAL DATABASE (SQLite)                    |
|  incidents | employees | departments | sla_rules | comments       |
|  incident_history | incident_assignments | application_settings    |
+-------------------------------------------------------------------+
```

---

## 11. Database Design

The SQLite database (`database/itsm_enterprise.db`) consists of 8 normalized tables defined in `database/schema.sql`:

1. **`departments`**: Stores IT departments (`INFRA`, `APPS`, `CLOUD`, `SEC`, `DESK`), leads, and descriptions.
2. **`employees`**: Stores support engineer records (`employee_code`, `name`, `email`, `department_id` FK, `designation`, `support_team`, `active_status`).
3. **`sla_rules`**: Configurable SLA target hours and warning thresholds per priority (`Critical`, `High`, `Medium`, `Low`).
4. **`incidents`**: Central ticket table with `incident_code`, `title`, `description`, `category`, `priority`, `status`, `reporter_name`, `assigned_employee_id` FK, `assigned_department_id` FK, `created_at`, `acknowledged_at`, `due_at`, `resolved_at`, `closed_at`, `resolution_notes`, `reopen_count`, and `is_synthetic`.
5. **`incident_history`**: Persistent audit log capturing `action`, `field_name`, `previous_value`, `new_value`, `details`, `performed_by`, and `created_at`.
6. **`incident_assignments`**: Assignment/reassignment timeline linking tickets to employees and departments.
7. **`comments`**: Internal engineering work notes and public comments linked to `incidents(id)` with cascade delete.
8. **`application_settings`**: Persistent key-value system configuration.

Indexes are created on `incident_code`, `priority`, `status`, `category`, `created_at`, `due_at`, `assigned_employee_id`, `assigned_department_id`, and `incident_history(incident_id, created_at)` to keep filtering and dashboard queries fast.

---

## 12. Module Description

- **`modules/incident_management.py` (`IncidentManagementService`)**: Implements validated CRUD, sequential `INC-YYYY-XXXX` code generation, multi-criteria filtering/sorting, assignment tracking, reopen detection, comments, and transaction-safe deletion.
- **`modules/sla_engine.py` (`SLAEngine`)**: Computes `due_at` from `sla_rules`, evaluates elapsed/remaining/resolution/acknowledgement hours, classifies tickets into 5 SLA states, and computes priority-wise compliance summaries. Designed with `business_hours_only` and `auto_pause_on_pending` hooks for future calendar expansion.
- **`modules/employee_management.py` (`EmployeeManagementService`)**: Manages staff onboarding/editing and aggregates active backlog, resolved counts, SLA compliance %, and average resolution hours per engineer and per support team.
- **`modules/analytics.py` (`AnalyticsEngine`)**: Computes 9 core KPIs with documented formulas, monthly trend series, category breakdowns, Priority-vs-Status cross-tabs, and Day-of-Week vs Hour-of-Day incident creation heatmaps.
- **`modules/intelligent_analysis.py` (`IntelligentIncidentAnalyzer`)**: Trains TF-IDF + Logistic Regression / Random Forest models with k-fold cross-validation, runs Z-score daily volume spike detection, groups recurring tickets via cosine similarity, clusters topics with K-Means, and synthesizes factual recommendations.
- **`modules/reporting.py` (`ReportingService`)**: Generates styled ReportLab PDF executive reports, 5-tab OpenPyXL Excel workbooks, UTF-8 BOM CSV extracts, and normalized Power BI CSV tables.
- **`modules/audit_history.py` (`AuditHistoryService`)**: Records and queries immutable lifecycle audit entries.

---

## 13. Implementation

The application was implemented in modular Python across `config.py`, `database/`, `modules/`, `components/`, `pages/`, and `utils/`, with `app.py` serving as the Streamlit entry point.

Key engineering safeguards implemented:
- **Transaction Safety:** All mutations execute inside `with db.transaction() as conn:` blocks that commit atomically or roll back on any exception.
- **Input Validation:** `utils/validators.py` validates title length, description depth, email format, priority/status enums, and SLA target bounds before database writes.
- **Persistence Across Restarts:** `initialize_database(seed_if_empty=True)` creates tables with `CREATE TABLE IF NOT EXISTS` and seeds synthetic sample data only when `employees` and `incidents` are both empty.
- **No Fabricated Data:** Metrics such as MTTA and Monthly Growth return `None` / `N/A` if prerequisite timestamps or >= 2 months of records do not exist.

---

## 14. Application Pages & Visual Verification

The live Streamlit server was started locally on `http://localhost:8501` (`Streamlit 1.68.0`, `Uvicorn`) and verified interactively in the browser pane. All 12 navigation pages are accessible from the dark-navy enterprise sidebar:

1. **Executive Overview** — 8 KPI cards, 6 interactive Plotly charts, Date/Priority/Department filters, Recent Activity table.
2. **Incident Management** — Full search/filter/sort table, Ticket Inspector with Update/Reassign, Work Notes/Comments, Ticket Audit History, and Delete confirmation.
3. **Create New Incident** — Ticket creation form with live SLA deadline preview and optional AI Category Suggestion assistant.
4. **SLA Monitoring** — Configurable SLA targets banner, 6 SLA state cards, SLA status donut, priority compliance bar chart, and Overdue/Approaching/Breached tabs.
5. **Employee Management** — Directory, workload visualization, Add/Edit employee forms, and Quick Assign queue balancing.
6. **Team Performance** — Team workload & SLA comparison charts and performance matrix.
7. **KPI Analytics** — 9 genuine KPI cards, expandable mathematical formulas, heatmaps, and Priority-vs-Status matrix.
8. **Intelligent Incident Analysis** — NLP Auto-Categorizer, Spike Detector, Repeated Incident Miner, K-Means Clustering, and Recommendations.
9. **Reports and Exports** — Executive PDF download, Multi-sheet Excel download, CSV extracts, and Power BI star-schema exports.
10. **Activity History** — Searchable, filterable persistent audit trail with CSV export.
11. **Settings and Configuration** — Configurable SLA rules, organization preferences, and synthetic demo data reset/reload.
12. **About Project** — Architecture and project overview summary.

*(Note: Static screenshot image files were not saved to disk during the session because interactive browser control was handed to the user during live inspection at `http://localhost:8501`.)*

---

## 15. Testing

Automated unit and integration tests were written in `tests/test_incidents.py`, `tests/test_sla.py`, and `tests/test_analytics.py` and executed using `pytest 9.2.0`:

- **Command:** `pytest -v`
- **Outcome:** **9 passed in 29.39s** (0 failed, 0 skipped).
- **Verified Behaviors:**
  - Sequential ticket generation, validation rejections, reopen tracking, comments, and deletion audit preservation.
  - Priority deadline arithmetic (4h / 8h / 24h / 72h) and 5-state SLA evaluation (`Within SLA`, `Approaching Deadline`, `Breached`, `Resolved Within SLA`, `Resolved After SLA`).
  - KPI calculations over >= 100 seeded records, TF-IDF classification, Z-score spike detection, K-Means clustering, CSV generation, ReportLab PDF binary output (`%PDF`), and OpenPyXL Excel binary output (`PK`).

---

## 16. Results and Discussion

Running the analytics, SLA, and ML pipelines on the seeded synthetic enterprise dataset (`140` incidents, `12` engineers, `5` departments) produced the following observed outputs:

- **Incident Status Distribution:** `17` Open, `10` In Progress, `6` Pending (`33` total active backlog), `56` Resolved, `51` Closed (`76.43%` resolution rate).
- **SLA Performance:** `59.29%` overall compliance (`83` compliant, `57` breached; `31` currently active overdue, `2` within SLA, `81` resolved within SLA, `26` resolved after SLA).
- **Turnaround Metrics:** Mean Time to Resolve (MTTR) = `21.93` hours; Mean Time to Acknowledge (MTTA) = `1.51` hours across `134` acknowledged tickets; Reopened Rate = `2.14%` (`3` reopened tickets).
- **Priority-wise SLA Breakdown:**
  - Critical (`36` tickets): `58.3%` compliant (`21` compliant, `15` breached)
  - High (`39` tickets): `51.3%` compliant (`20` compliant, `19` breached)
  - Medium (`34` tickets): `58.8%` compliant (`20` compliant, `14` breached)
  - Low (`31` tickets): `71.0%` compliant (`22` compliant, `9` breached)
- **Intelligent Incident Analysis:**
  - TF-IDF + Logistic Regression achieved `96.43%` 5-fold cross-validation accuracy on the synthetic corpus (high accuracy reflects structured synthetic incident templates; real-world noisy ticket text typically exhibits lower accuracy).
  - TF-IDF + Random Forest achieved `96.43%` 5-fold cross-validation accuracy.
  - Z-score daily spike detector (`threshold = 1.8`) flagged `3` anomalous volume days.
  - Cosine-similarity analysis (`threshold = 0.65`) identified `34` recurring incident template groups.
- **Generated Deliverables:** Verified `data/sample_incidents.csv`, `reports/sample_executive_report.pdf`, and `reports/sample_analytics_workbook.xlsx` on disk.

---

## 17. Limitations

1. **Elapsed Wall-Clock SLA Mode (v1):** The current SLA engine calculates elapsed calendar hours (`24x7`) rather than skipping weekends/holidays via a business-hours calendar.
2. **Embedded SQLite Concurrency:** SQLite is ideal for single-node departmental deployments and demonstrations, whereas high-concurrency multi-region enterprise environments would require PostgreSQL.
3. **No Role-Based Access Control (RBAC):** The current release captures actor names on actions and comments without enforcing login authentication or role permissions.
4. **Synthetic Demonstration Dataset:** Pre-seeded incidents are synthetic templates (`is_synthetic = 1`), meaning ML cross-validation scores on seeded data are cleaner than real-world multi-author ticket logs.

---

## 18. Future Scope

- **Business-Hour & Holiday Calendars:** Implement the reserved `business_hours_only` and `auto_pause_on_pending` flags in `SLAEngine` so Pending vendor-wait states pause the SLA clock.
- **Multi-User Authentication & RBAC:** Integrate OAuth2/SSO or role-based views (End User, L1/L2 Engineer, Service Manager, Admin).
- **Automated Alerting Integrations:** Add webhook/SMTP notifications to Slack, Microsoft Teams, or email when a ticket reaches `Approaching Deadline` or `Breached`.
- **PostgreSQL & REST API Layer:** Expose FastAPI microservices backed by PostgreSQL for external monitoring tools (Prometheus, Grafana, SIEM) to auto-create incidents.

---

## 19. Conclusion

The **Enterprise Incident Management and SLA Analytics System** successfully delivers an end-to-end, database-backed ITSM platform combining operational ticket CRUD, real-time SLA governance, team performance tracking, applied NLP/ML intelligence, automated executive reporting, and Power BI integration. Every KPI, chart, export, and audit record is derived dynamically from persistent SQLite data, making the system both academically rigorous and practically useful as a reference enterprise IT operations solution.

---

## 20. References

1. AXELOS, *ITIL Foundation: ITIL 4 Edition*, TSO (The Stationery Office), 2019.
2. Streamlit Documentation, *Build Data Apps in Python*, https://docs.streamlit.io/
3. SQLite Documentation, *SQLite Foreign Key Support & Transactions*, https://www.sqlite.org/docs.html
4. Scikit-Learn Documentation, *Working With Text Data (TF-IDF, Classification & Clustering)*, https://scikit-learn.org/
5. Plotly Python Open Source Graphing Library, https://plotly.com/python/
6. ReportLab User Guide, *PDF Generation in Python*, https://docs.reportlab.com/
7. OpenPyXL Documentation, *A Python library to read/write Excel 2010 xlsx/xlsm files*, https://openpyxl.readthedocs.io/
8. Microsoft Learn, *Power BI Desktop Star Schema & DAX Reference*, https://learn.microsoft.com/power-bi/
