# Project Presentation Outline (B.Tech CSE - AI & ML)

## Slide 1: Title Slide
- **Title:** Enterprise Incident Management and SLA Analytics System
- **Domain:** IT Service Management (ITSM), Operational Analytics & Applied NLP
- **Candidate / Program:** Final-Year B.Tech CSE (AI & ML) Internship Project

## Slide 2: Problem Statement & Motivation
- Challenges in manual/spreadsheet-based IT incident tracking: delayed escalations, missed SLA deadlines, lack of workload visibility, and no root-cause pattern detection.
- Need for a centralized, database-backed ITSM + SLA intelligence system.

## Slide 3: Project Objectives
- Full incident lifecycle CRUD with persistent SQLite audit logging.
- Automated priority-based SLA deadline calculation and breach alerting.
- Genuine KPI calculation (MTTR, MTTA, SLA Compliance %, Resolution %, Reopened Rate).
- Applied ML/NLP for ticket categorization, spike detection, and recurring issue clustering.
- Automated PDF/Excel/CSV reporting and Power BI integration.

## Slide 4: System Architecture & Tech Stack
- **Frontend:** Streamlit, Custom Enterprise CSS, Plotly.
- **Backend Services:** Modular Python (`incident_management`, `sla_engine`, `employee_management`, `analytics`, `intelligent_analysis`, `reporting`, `audit_history`).
- **Database:** 8-table normalized SQLite relational schema with foreign keys & indexes.
- **Reporting & BI:** ReportLab (PDF), OpenPyXL (Excel), Power BI Star-Schema CSVs.

## Slide 5: Database Schema (ER Overview)
- Core entities: `departments`, `employees`, `sla_rules`, `incidents`, `incident_history`, `incident_assignments`, `comments`, `application_settings`.
- Transaction safety and persistent audit logging.

## Slide 6: SLA Monitoring Engine
- Configurable priority targets (Critical: 4h, High: 8h, Medium: 24h, Low: 72h).
- 5-state classification: `Within SLA`, `Approaching Deadline`, `Breached`, `Resolved Within SLA`, `Resolved After SLA`.
- Extensible architecture for business-hour calendars and paused states.

## Slide 7: Advanced KPI & Team Analytics
- Definitions & live computations for MTTR, MTTA, SLA Compliance Rate, Backlog Age, Monthly Growth, and Day/Hour heatmaps.
- Engineer & support team workload comparison.

## Slide 8: Intelligent Incident Analysis (AI/ML Module)
- TF-IDF + Logistic Regression / Random Forest category prediction with k-fold cross-validation.
- Z-score daily volume spike detection.
- Cosine similarity recurring incident mining & K-Means exploratory clustering.

## Slide 9: Automated Reporting & Power BI Integration
- Live demonstration of PDF executive report, multi-sheet Excel workbook, and Power BI DAX dashboard integration.

## Slide 10: Testing, Results, Limitations & Future Scope
- Automated `pytest` verification across CRUD, SLA math, KPIs, ML pipelines, and PDF/Excel/CSV exports.
- Limitations (elapsed-hour SLA v1, single-node SQLite, synthetic demo dataset).
- Future scope (business-hour calendars, email/Slack webhooks, PostgreSQL/RBAC multi-tenancy).
