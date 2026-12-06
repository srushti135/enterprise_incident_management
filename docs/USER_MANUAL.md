# Installation Guide & User Manual

## 1. System Requirements & Installation

- **Operating System:** Windows 10/11, macOS, or Linux
- **Python Version:** Python 3.10 – 3.12
- **Disk Space:** ~500 MB (for Python virtual environment and analytics packages)

### Setup Steps
1. Open a terminal in `enterprise_incident_management/`.
2. Create a Python virtual environment:
   ```bash
   python -m venv .venv
   ```
3. Activate the environment:
   - **Windows PowerShell:** `.\.venv\Scripts\Activate.ps1`
   - **Linux/macOS:** `source .venv/bin/activate`
4. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
5. Launch the web application:
   ```bash
   streamlit run app.py
   ```
6. Open the displayed local URL (typically `http://localhost:8501`) in a browser.

---

## 2. Page-by-Page User Manual

### 2.1 Executive Overview
- Use the top **Dashboard Filters** expander to filter by **Start Date**, **End Date**, **Priority**, and **Department**.
- Review the 8 top-level KPI cards (Total, Open, In Progress, Resolved, Closed, Critical, SLA Compliance, MTTR).
- Hover over interactive Plotly charts to inspect counts, SLA compliance trends, category breakdowns, and team workload.
- Scroll to **Recent Incident Activity** to review the latest audit events.

### 2.2 Incident Management
- **Search & Filter:** Filter tickets by keyword (ID, title, description, reporter, assignee), priority, status, category, and department. Sort by date, priority, status, due date, or elapsed hours.
- **Update & Reassign:** Select any ticket from the dropdown below the table, modify fields or resolution notes, reassign to another engineer, and click **Save Incident Changes**.
- **Work Notes & Comments:** Post internal engineering notes or public comments.
- **Ticket Audit History:** Inspect every historical change made to the selected ticket.
- **Delete Ticket:** Confirm via the checkbox before permanently deleting a ticket; a `DELETED` entry remains in the audit log.

### 2.3 Create New Incident
- Optionally expand **AI Auto-Category Assistant** to paste symptom text and auto-populate a recommended category.
- Fill in Title, Description, Reporter Name, Priority, Status, Assignee, and Creation Date/Time.
- Preview the automatically computed SLA deadline and click **Create Incident Ticket**.

### 2.4 SLA Monitoring
- Monitor **Active Overdue**, **Approaching Deadline**, **Within SLA**, **Resolved Within SLA**, and **Resolved After SLA** tickets.
- Inspect the priority-wise SLA compliance summary table and filter tabs for immediate escalation.

### 2.5 Employee Management & Team Performance
- Add new engineers or edit existing profiles (department, designation, support team, active status).
- Use **Quick Assign Incident** to balance active backlog queues.
- Switch to **Team Performance** to compare team SLA compliance rates, backlog counts, and average resolution hours.

### 2.6 KPI Analytics & Intelligent Incident Analysis
- **KPI Analytics:** View all 9 ITIL KPIs with expandable formulas, Day-of-Week vs Hour-of-Day heatmaps, and Priority vs Status cross-tabulations.
- **Intelligent Incident Analysis:** Train and test the TF-IDF category classifier, adjust Z-score spike thresholds, mine repeated incident clusters via cosine similarity, run exploratory K-Means clustering, and review data-driven recommendations.

### 2.7 Reports and Exports
- Filter the report scope if desired, then click **Download Executive PDF Report**, **Download Multi-Sheet Excel (.xlsx)**, or download CSV extracts (including Power BI star-schema files).

### 2.8 Activity History & Settings
- **Activity History:** Search and export the persistent SQLite audit log.
- **Settings and Configuration:** Adjust SLA target hours and warning thresholds per priority, update organization name, or reset/reload the synthetic demonstration dataset.
