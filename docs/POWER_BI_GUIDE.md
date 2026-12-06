# Power BI Integration & Implementation Guide

## Enterprise Incident Management and SLA Analytics System

This guide explains how to connect the CSV data extracts produced by the **Enterprise Incident Management and SLA Analytics System** to **Microsoft Power BI Desktop**, establish a relational star schema, create DAX measures for SLA compliance, and build executive and team performance dashboards.

> **Note:** Power BI Desktop is an external Windows desktop tool. The application generates clean, normalized CSV fact and dimension datasets (via **Reports and Exports → Power BI Star-Schema CSV Exports**) so you can import them directly into Power BI Desktop without manual cleaning.

---

## 1. Exporting Datasets from the Application

1. Launch the Streamlit application (`streamlit run app.py`).
2. Navigate to **Reports and Exports** in the sidebar.
3. Under **Power BI Star-Schema CSV Exports**, download the four normalized CSV files into a dedicated folder (e.g., `powerbi_data/`):
   - `incidents_fact.csv` — Fact table containing incident lifecycle timestamps, elapsed hours, SLA targets, compliance flags, and foreign keys (`assigned_employee_id`, `assigned_department_id`, `priority`).
   - `employees_dim.csv` — Support engineer dimension (`employee_id`, `employee_code`, `employee_name`, `department_id`, `designation`, `support_team`, `active_status`).
   - `departments_dim.csv` — Department dimension (`department_id`, `department_name`, `department_code`, `lead_name`).
   - `sla_rules_dim.csv` — SLA rules dimension (`rule_id`, `priority`, `target_hours`, `warning_threshold_pct`).

---

## 2. How to Import CSV Files into Power BI Desktop

1. Open **Power BI Desktop**.
2. Click **Home → Get Data → Text/CSV**.
3. Select `incidents_fact.csv`, verify UTF-8 encoding and delimiter `,`, and click **Transform Data** (or **Load**).
4. Repeat for `employees_dim.csv`, `departments_dim.csv`, and `sla_rules_dim.csv`.
5. In **Power Query Editor**:
   - Confirm `Use First Row as Headers` is applied.
   - Verify data types:
     - `created_at`, `acknowledged_at`, `due_at`, `resolved_at`, `closed_at` → **Date/Time**
     - `created_date` → **Date**
     - `resolution_hours`, `acknowledgement_hours`, `elapsed_hours`, `sla_target_hours` → **Decimal Number**
     - `sla_compliant` → **True/False**
     - `reopen_count`, `incident_id`, `assigned_employee_id`, `assigned_department_id` → **Whole Number**
6. Click **Close & Apply**.

---

## 3. Establishing Table Relationships (Star Schema)

Open **Model View** in Power BI Desktop and configure the following one-to-many (`1:*`) single-direction relationships:

| From Table (Dimension - 1) | Column | To Table (Fact - *) | Column | Cardinality |
|---|---|---|---|---|
| `employees_dim` | `employee_id` | `incidents_fact` | `assigned_employee_id` | One-to-Many (`1:*`) |
| `departments_dim` | `department_id` | `incidents_fact` | `assigned_department_id` | One-to-Many (`1:*`) |
| `sla_rules_dim` | `priority` | `incidents_fact` | `priority` | One-to-Many (`1:*`) |

*(Optional)* Create a dedicated `Calendar` date table using DAX:
```dax
Date_Dim =
CALENDAR(
    MIN(incidents_fact[created_date]),
    MAX(incidents_fact[created_date])
)
```
And relate `Date_Dim[Date]` (`1`) → `incidents_fact[created_date]` (`*`).

---

## 4. Essential DAX Measures (KPIs & SLA Compliance)

Create a `_Measures` table (**Home → Enter Data**) and add the following DAX measures:

```dax
Total Incidents = COUNTROWS(incidents_fact)

Open Backlog =
CALCULATE(
    COUNTROWS(incidents_fact),
    incidents_fact[status] IN {"Open", "In Progress", "Pending"}
)

Resolved Incidents =
CALCULATE(
    COUNTROWS(incidents_fact),
    incidents_fact[status] IN {"Resolved", "Closed"}
)

SLA Compliant Count =
CALCULATE(
    COUNTROWS(incidents_fact),
    incidents_fact[sla_compliant] = TRUE()
)

SLA Breached Count =
CALCULATE(
    COUNTROWS(incidents_fact),
    incidents_fact[sla_compliant] = FALSE()
)

SLA Compliance % =
DIVIDE([SLA Compliant Count], [Total Incidents], 0)

MTTR (Hours) =
AVERAGE(incidents_fact[resolution_hours])

MTTA (Hours) =
AVERAGE(incidents_fact[acknowledgement_hours])

Resolution Rate % =
DIVIDE([Resolved Incidents], [Total Incidents], 0)

Reopened Rate % =
DIVIDE(
    CALCULATE(COUNTROWS(incidents_fact), incidents_fact[reopen_count] > 0),
    [Total Incidents],
    0
)
```
Format `SLA Compliance %`, `Resolution Rate %`, and `Reopened Rate %` as **Percentage** (1 or 2 decimal places).

---

## 5. Building the Executive & Team Performance Dashboards

### Page 1: Executive KPI & SLA Overview
- **KPI Cards (Top Row):** `Total Incidents`, `Open Backlog`, `SLA Compliance %`, `MTTR (Hours)`, `SLA Breached Count`.
- **Incident Trend Line & Stacked Column Chart:** Axis = `created_month`, Column Values = `Total Incidents`, Line Value = `SLA Compliance %`.
- **Donut Chart:** Legend = `sla_status`, Values = `Total Incidents`.
- **Clustered Bar Chart:** Axis = `priority` (Critical, High, Medium, Low), Values = `SLA Compliant Count` & `SLA Breached Count`.
- **Slicers:** `priority`, `departments_dim[department_name]`, `created_date` (Between slider).

### Page 2: Team & Engineer Performance Dashboard
- **Stacked Bar Chart:** Axis = `employees_dim[support_team]`, Legend = `status`, Values = `Total Incidents`.
- **Matrix Visual:** Rows = `employees_dim[support_team]` → `employees_dim[employee_name]`; Values = `Total Incidents`, `Open Backlog`, `Resolved Incidents`, `SLA Compliance %`, `MTTR (Hours)`.
- **Conditional Formatting:** Apply red/amber/green background data bars or rules on `SLA Compliance %` (Green >= 90%, Amber 75–89.9%, Red < 75%).
