"""SQLite database manager, transaction handling, and synthetic sample data generator."""

from __future__ import annotations

import random
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, Generator, Iterable, List, Optional

import pandas as pd

from config import (
    DB_PATH,
    DEFAULT_DEPARTMENTS,
    DEFAULT_SETTINGS,
    DEFAULT_SLA_RULES,
    SAMPLE_CSV_PATH,
    SCHEMA_PATH,
    ensure_directories,
    get_logger,
)
from utils.date_utils import ISO_FORMAT, add_hours, now_utc_str

logger = get_logger(__name__)

# Synthetic employee profiles (clearly labeled synthetic demo records)
SAMPLE_EMPLOYEES = [
    ("EMP-1001", "Aarav Mehta", "aarav.mehta@agnirva-demo.local", "INFRA", "Senior Network Engineer", "Network Ops L2", 1),
    ("EMP-1002", "Sneha Iyer", "sneha.iyer@agnirva-demo.local", "INFRA", "Infrastructure Specialist", "Core Infra L3", 1),
    ("EMP-1003", "Rohan Verma", "rohan.verma@agnirva-demo.local", "INFRA", "Systems Administrator", "Network Ops L2", 1),
    ("EMP-1004", "Priya Nair", "priya.nair@agnirva-demo.local", "APPS", "Lead Application Engineer", "Enterprise Apps L3", 1),
    ("EMP-1005", "Karthik Reddy", "karthik.reddy@agnirva-demo.local", "APPS", "Application Support Analyst", "Enterprise Apps L2", 1),
    ("EMP-1006", "Divya Menon", "divya.menon@agnirva-demo.local", "CLOUD", "Database Reliability Engineer", "DB & Cloud SRE", 1),
    ("EMP-1007", "Siddharth Joshi", "siddharth.joshi@agnirva-demo.local", "CLOUD", "Cloud DevOps Engineer", "DB & Cloud SRE", 1),
    ("EMP-1008", "Ananya Sharma", "ananya.sharma@agnirva-demo.local", "CLOUD", "Senior Platform Engineer", "DB & Cloud SRE", 1),
    ("EMP-1009", "Vikram Malhotra", "vikram.malhotra@agnirva-demo.local", "SEC", "Security Operations Lead", "SOC & IAM", 1),
    ("EMP-1010", "Neha Kapoor", "neha.kapoor@agnirva-demo.local", "SEC", "IAM Security Analyst", "SOC & IAM", 1),
    ("EMP-1011", "Meera Deshmukh", "meera.deshmukh@agnirva-demo.local", "DESK", "Service Desk Team Lead", "Service Desk L1", 1),
    ("EMP-1012", "Arjun Kulkarni", "arjun.kulkarni@agnirva-demo.local", "DESK", "Workplace Support Engineer", "Service Desk L1", 1),
]

INCIDENT_TEMPLATES = [
    # Network & Connectivity
    ("Network & Connectivity", "INFRA", "Corporate VPN gateway intermittent packet drops",
     "Remote users across Mumbai and Bengaluru report frequent AnyConnect VPN tunnel disconnects and high packet loss during peak morning login hours.", "High"),
    ("Network & Connectivity", "INFRA", "Core distribution switch BGP session flap",
     "Core switch SW-CORE-02 logged repeated BGP neighbor state resets causing brief routing instability across VLAN 120 and VLAN 140.", "Critical"),
    ("Network & Connectivity", "INFRA", "Internal DNS resolver timeout for intranet zones",
     "Secondary DNS forwarder experienced query latency spikes above 2000ms resulting in intermittent hostname resolution errors for ERP clients.", "High"),
    ("Network & Connectivity", "INFRA", "Branch office MPLS circuit utilization above 95%",
     "Pune branch WAN link saturated due to unscheduled backup replication traffic impacting VoIP and SaaS responsiveness.", "Medium"),
    ("Network & Connectivity", "INFRA", "Campus Wi-Fi RADIUS authentication delay",
     "Employees in Building B unable to associate to corporate SSID due to RADIUS timeout against primary NPS server.", "Medium"),

    # Hardware & Infrastructure
    ("Hardware & Infrastructure", "INFRA", "SAN storage controller predictive disk failure",
     "Storage array LUN-04 reported SMART predictive failure warning on bay 14 SAS drive; RAID group remains online in degraded redundancy.", "High"),
    ("Hardware & Infrastructure", "INFRA", "Data center blade server dual PSU fault",
     "ESXi host ESX-PROD-09 lost power supply unit B following PDU breaker trip in rack R14; immediate hardware replacement needed.", "Critical"),
    ("Hardware & Infrastructure", "INFRA", "UPS battery runtime below threshold in Server Room B",
     "Facility monitoring triggered battery health alert on APC Smart-UPS unit showing 12 minutes estimated runtime under current load.", "Medium"),
    ("Hardware & Infrastructure", "INFRA", "KVM over IP console unresponsive on rack R08",
     "Remote out-of-band management interface unreachable for rack R08 servers; physical console check scheduled.", "Low"),

    # Software & Applications
    ("Software & Applications", "APPS", "ERP invoice posting API returning HTTP 500",
     "Finance users unable to finalize GST invoice batches; application logs show NullPointerException in tax calculation microservice.", "Critical"),
    ("Software & Applications", "APPS", "CRM webhook synchronization timeout with billing portal",
     "Customer order updates from CRM delayed by over 45 minutes due to downstream webhook read timeout and retry queue buildup.", "High"),
    ("Software & Applications", "APPS", "HR self-service portal slow page load on payslip tab",
     "Employees report 18-second response time when downloading monthly PDF payslips during payroll release window.", "Medium"),
    ("Software & Applications", "APPS", "Internal inventory dashboard export formatting glitch",
     "CSV export column headers misaligned in warehouse reporting module after minor UI release v4.2.1.", "Low"),
    ("Software & Applications", "APPS", "SSO SAML assertion validation error on Analytics BI",
     "Users redirected back to IdP login loop with invalid audience URI error when opening enterprise BI workspace.", "High"),

    # Database & Storage
    ("Database & Storage", "CLOUD", "Production PostgreSQL connection pool exhaustion",
     "Primary order-processing PostgreSQL instance hit max_connections=500 limit causing application threads to queue and fail.", "Critical"),
    ("Database & Storage", "CLOUD", "Oracle reporting tablespace utilization at 96%",
     "DATA_RPT tablespace crossed critical free-space watermark during nightly ETL batch; autoextend requires additional ASM disk.", "High"),
    ("Database & Storage", "CLOUD", "Read-replica database replication lag exceeding 180s",
     "Analytics read replica lagging behind primary node due to long-running reporting queries holding WAL replay locks.", "Medium"),
    ("Database & Storage", "CLOUD", "Nightly incremental backup verification checksum mismatch",
     "Automated restore validation flagged block checksum mismatch on archival backup set BK-2026-ARC; re-run initiated.", "Medium"),
    ("Database & Storage", "CLOUD", "Archive NFS mount permission reset after patch",
     "Legacy log archival script failed with permission denied when writing compressed audit logs to NFS export.", "Low"),

    # Security & Access
    ("Security & Access", "SEC", "Expired TLS certificate on external API gateway",
     "Public partner API endpoint serving expired SSL/TLS certificate causing automated client handshake failures.", "Critical"),
    ("Security & Access", "SEC", "Repeated Active Directory account lockouts for finance group",
     "Multiple finance users locked out every 15 minutes; security logs trace failed NTLM tokens to stale mapped drive session.", "High"),
    ("Security & Access", "SEC", "SIEM alert: anomalous SSH brute-force attempts on bastion",
     "SOC firewall telemetry detected 1,400 failed SSH login attempts from external scanner subnet targeting jump host.", "High"),
    ("Security & Access", "SEC", "Role-based access provisioning delay for new joiners",
     "Automated IAM birthright role sync skipped 6 onboarding tickets in Okta-to-AD connector.", "Medium"),
    ("Security & Access", "SEC", "USB mass storage policy exception request verification",
     "Endpoint DLP blocked approved encrypted drive for engineering lab transfer; policy group update requested.", "Low"),

    # Cloud & DevOps
    ("Cloud & DevOps", "CLOUD", "Kubernetes ingress pods in CrashLoopBackOff",
     "Production checkout namespace experiencing OOMKilled restarts on payment-worker pods following traffic surge.", "Critical"),
    ("Cloud & DevOps", "CLOUD", "CI/CD build agent disk utilization at 99%",
     "Jenkins and GitHub Actions self-hosted runners failing Docker image builds due to unpruned layer cache.", "High"),
    ("Cloud & DevOps", "CLOUD", "Terraform state lock stuck after aborted pipeline",
     "Infrastructure deployment pipeline blocked by stale DynamoDB state lock left by canceled runner job.", "Medium"),
    ("Cloud & DevOps", "CLOUD", "Container registry pull rate-limit warning",
     "Staging cluster image pulls throttled during parallel microservice rollout; mirror cache configuration needed.", "Low"),

    # Email & Collaboration
    ("Email & Collaboration", "DESK", "Exchange outbound mail queue backlog delaying alerts",
     "Automated notification emails delayed by 90 minutes due to SMTP smart-host throttling and retry queue saturation.", "High"),
    ("Email & Collaboration", "DESK", "Microsoft Teams meeting audio jitter for conference rooms",
     "Executive boardroom AV bridge reporting packet jitter and robotic audio during external client calls.", "Medium"),
    ("Email & Collaboration", "DESK", "Shared mailbox calendar delegation sync failure",
     "Executive assistant unable to edit recurring calendar invites in shared leadership mailbox on Outlook desktop.", "Low"),

    # Endpoint & Workplace
    ("Endpoint & Workplace", "DESK", "Windows cumulative update BSOD on Dell Latitude fleet",
     "Twelve engineering laptops entered recovery loop after overnight patch KB50421; rollback package pushed via Intune.", "Critical"),
    ("Endpoint & Workplace", "DESK", "BitLocker recovery key prompt after BIOS firmware update",
     "Users prompted for 48-digit BitLocker recovery PIN after automated Dell Command Update reboot.", "High"),
    ("Endpoint & Workplace", "DESK", "Floor 3 network multifunction printer spooler crash",
     "Print server spooler service crashing intermittently when processing large CAD PDF print jobs.", "Medium"),
    ("Endpoint & Workplace", "DESK", "VDI desktop session freeze on idle resume",
     "Virtual desktop users report black screen for 30 seconds after waking thin client from sleep mode.", "Low"),
]

REPORTERS = [
    "Nikhil Rao", "Pooja Agarwal", "Sandeep Chawla", "Kavita Krishnan",
    "Manish Tiwari", "Ritu Bhatia", "Gaurav Saxena", "Shruti Bansal",
    "Deepak Nambiar", "Tanvi Gokhale", "Harishankar Pillai", "Nandini Bose",
]


class DatabaseManager:
    """Manages SQLite connections, schema migrations, transactions, and demo seeding."""

    def __init__(self, db_path: Path | str = DB_PATH) -> None:
        self.db_path = Path(db_path)
        ensure_directories()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)

    def get_connection(self) -> sqlite3.Connection:
        """Create a new SQLite connection with foreign keys enabled."""
        conn = sqlite3.connect(str(self.db_path), timeout=30.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        return conn

    @contextmanager
    def transaction(self) -> Generator[sqlite3.Connection, None, None]:
        """Provide a transactional database connection that rolls back on error."""
        conn = self.get_connection()
        try:
            conn.execute("BEGIN;")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def execute_query(self, sql: str, params: Iterable[Any] = ()) -> List[Dict[str, Any]]:
        """Execute a read-only SELECT query and return list of dicts."""
        conn = self.get_connection()
        try:
            cur = conn.execute(sql, tuple(params))
            return [dict(row) for row in cur.fetchall()]
        finally:
            conn.close()

    def execute_one(self, sql: str, params: Iterable[Any] = ()) -> Optional[Dict[str, Any]]:
        """Execute a SELECT query returning a single dict or None."""
        rows = self.execute_query(sql, params)
        return rows[0] if rows else None

    def initialize_database(self, seed_if_empty: bool = True) -> None:
        """Initialize schema safely without overwriting existing user data."""
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        conn = self.get_connection()
        try:
            conn.executescript(schema_sql)
            conn.commit()
        finally:
            conn.close()

        self._ensure_reference_data()

        if seed_if_empty:
            emp_count = self.execute_one("SELECT COUNT(*) AS cnt FROM employees")["cnt"]
            inc_count = self.execute_one("SELECT COUNT(*) AS cnt FROM incidents")["cnt"]
            if emp_count == 0 and inc_count == 0:
                logger.info("Empty database detected. Seeding initial synthetic enterprise dataset...")
                self.seed_synthetic_data(num_incidents=140)

    def _ensure_reference_data(self) -> None:
        """Insert default departments, SLA rules, and settings if missing."""
        now = now_utc_str()
        with self.transaction() as conn:
            for name, code, lead_name, description in DEFAULT_DEPARTMENTS:
                conn.execute(
                    """
                    INSERT OR IGNORE INTO departments (name, code, lead_name, description, created_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (name, code, lead_name, description, now),
                )

            for priority, rule in DEFAULT_SLA_RULES.items():
                conn.execute(
                    """
                    INSERT OR IGNORE INTO sla_rules
                    (priority, target_hours, warning_threshold_pct, business_hours_only, description, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    (
                        priority,
                        rule["target_hours"],
                        rule["warning_threshold_pct"],
                        rule["business_hours_only"],
                        rule["description"],
                        now,
                    ),
                )

            for key, (val, desc) in DEFAULT_SETTINGS.items():
                conn.execute(
                    """
                    INSERT OR IGNORE INTO application_settings (setting_key, setting_value, description, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (key, val, desc, now),
                )

    def reset_demo_data(self, num_incidents: int = 140) -> int:
        """Clear operational tables and reload realistic synthetic sample data."""
        with self.transaction() as conn:
            conn.execute("DELETE FROM comments;")
            conn.execute("DELETE FROM incident_assignments;")
            conn.execute("DELETE FROM incident_history;")
            conn.execute("DELETE FROM incidents;")
            conn.execute("DELETE FROM employees;")
        self._ensure_reference_data()
        return self.seed_synthetic_data(num_incidents=num_incidents)

    def seed_synthetic_data(self, num_incidents: int = 140, seed: int = 42) -> int:
        """Generate realistic synthetic IT incidents, employees, assignments, comments, and audit trail."""
        rng = random.Random(seed)
        now_dt = datetime.now().replace(minute=0, second=0, microsecond=0)

        with self.transaction() as conn:
            dept_rows = conn.execute("SELECT id, code, name FROM departments").fetchall()
            dept_by_code = {r["code"]: dict(r) for r in dept_rows}

            # Insert employees if not present
            emp_by_dept: Dict[str, List[Dict[str, Any]]] = {code: [] for code in dept_by_code}
            for emp_code, name, email, dept_code, designation, team, active in SAMPLE_EMPLOYEES:
                dept_id = dept_by_code[dept_code]["id"]
                ts = (now_dt - timedelta(days=200)).strftime(ISO_FORMAT)
                conn.execute(
                    """
                    INSERT OR IGNORE INTO employees
                    (employee_code, name, email, department_id, designation, support_team, active_status, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (emp_code, name, email, dept_id, designation, team, active, ts, ts),
                )

            emp_rows = conn.execute(
                """
                SELECT e.id, e.name, e.department_id, e.support_team, d.code AS dept_code
                FROM employees e
                JOIN departments d ON e.department_id = d.id
                WHERE e.active_status = 1
                """
            ).fetchall()
            for r in emp_rows:
                emp_by_dept.setdefault(r["dept_code"], []).append(dict(r))

            sla_rows = conn.execute("SELECT priority, target_hours FROM sla_rules").fetchall()
            sla_targets = {r["priority"]: float(r["target_hours"]) for r in sla_rows}

            # Create realistic historical spread over 180 days + intentional recent spikes
            created_count = 0
            for idx in range(1, num_incidents + 1):
                # Inject a realistic incident volume spike in the last 3-6 days on VPN/Database
                if idx <= 12:
                    days_ago = rng.uniform(0.1, 3.5)
                    template = INCIDENT_TEMPLATES[0] if idx % 2 == 0 else INCIDENT_TEMPLATES[14]
                elif idx <= 28:
                    # Recent active tickets (mix of Within SLA, Approaching, and Breached)
                    days_ago = rng.uniform(0.05, 5.0)
                    template = rng.choice(INCIDENT_TEMPLATES)
                else:
                    days_ago = rng.uniform(5.0, 175.0)
                    template = rng.choice(INCIDENT_TEMPLATES)

                category, dept_code, base_title, base_desc, base_priority = template
                # Slight priority variation for realism
                priority = base_priority
                if rng.random() < 0.15:
                    priority = rng.choice(["Critical", "High", "Medium", "Low"])

                created_dt = now_dt - timedelta(days=days_ago, minutes=rng.randint(0, 55))
                created_str = created_dt.strftime(ISO_FORMAT)
                target_hrs = sla_targets.get(priority, 24.0)
                due_str = add_hours(created_str, target_hrs)

                dept_info = dept_by_code[dept_code]
                candidates = emp_by_dept.get(dept_code, [])
                assigned_emp = rng.choice(candidates) if candidates else None
                emp_id = assigned_emp["id"] if assigned_emp else None
                support_team = assigned_emp["support_team"] if assigned_emp else "General IT"

                # Status distribution based on age
                if days_ago > 10:
                    status = rng.choices(
                        ["Resolved", "Closed", "In Progress", "Open", "Pending"],
                        weights=[44, 46, 5, 2, 3],
                    )[0]
                elif days_ago > 2:
                    status = rng.choices(
                        ["Open", "In Progress", "Pending", "Resolved", "Closed"],
                        weights=[22, 32, 16, 22, 8],
                    )[0]
                else:
                    status = rng.choices(
                        ["Open", "In Progress", "Pending", "Resolved"],
                        weights=[38, 35, 15, 12],
                    )[0]

                # Acknowledgement timestamp (for MTTA)
                ack_minutes = rng.randint(5, 95) if priority in ("Critical", "High") else rng.randint(15, 240)
                ack_dt = created_dt + timedelta(minutes=ack_minutes)
                if ack_dt > now_dt:
                    ack_dt = now_dt - timedelta(minutes=2)
                acknowledged_str = None if (status == "Open" and rng.random() < 0.45) else ack_dt.strftime(ISO_FORMAT)

                resolved_str = None
                closed_str = None
                resolution_notes = None
                updated_dt = ack_dt if acknowledged_str else created_dt

                if status in ("Resolved", "Closed"):
                    # ~76% resolved within SLA, ~24% breached SLA
                    if rng.random() < 0.76:
                        res_hours = rng.uniform(0.25 * target_hrs, 0.94 * target_hrs)
                    else:
                        res_hours = rng.uniform(1.08 * target_hrs, 1.85 * target_hrs)
                    res_dt = created_dt + timedelta(hours=res_hours)
                    if res_dt > now_dt:
                        res_dt = now_dt - timedelta(minutes=10)
                    resolved_str = res_dt.strftime(ISO_FORMAT)
                    updated_dt = res_dt
                    resolution_notes = (
                        f"[Synthetic Sample Resolution] Root cause isolated in {category.lower()}; "
                        f"remediation verified by {assigned_emp['name'] if assigned_emp else 'Support Team'}."
                    )
                    if status == "Closed":
                        close_dt = min(now_dt, res_dt + timedelta(hours=rng.uniform(0.5, 6.0)))
                        closed_str = close_dt.strftime(ISO_FORMAT)
                        updated_dt = close_dt

                reopen_count = 1 if (status in ("In Progress", "Resolved", "Closed") and rng.random() < 0.08) else 0
                incident_code = f"INC-{created_dt.year}-{idx:04d}"
                reporter = rng.choice(REPORTERS)
                suffix = f" [Node-{rng.randint(1, 12):02d}]" if idx % 3 == 0 else ""
                title = f"{base_title}{suffix}"

                cur = conn.execute(
                    """
                    INSERT INTO incidents (
                        incident_code, title, description, category, priority, status,
                        reporter_name, assigned_employee_id, assigned_department_id, support_team,
                        created_at, acknowledged_at, due_at, resolved_at, closed_at, updated_at,
                        resolution_notes, reopen_count, is_synthetic
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
                    """,
                    (
                        incident_code,
                        title,
                        base_desc,
                        category,
                        priority,
                        status,
                        reporter,
                        emp_id,
                        dept_info["id"],
                        support_team,
                        created_str,
                        acknowledged_str,
                        due_str,
                        resolved_str,
                        closed_str,
                        updated_dt.strftime(ISO_FORMAT),
                        resolution_notes,
                        reopen_count,
                    ),
                )
                incident_id = cur.lastrowid
                created_count += 1

                # Assignment record
                if emp_id is not None:
                    conn.execute(
                        """
                        INSERT INTO incident_assignments
                        (incident_id, employee_id, department_id, assigned_by, assigned_at, notes)
                        VALUES (?, ?, ?, ?, ?, ?)
                        """,
                        (
                            incident_id,
                            emp_id,
                            dept_info["id"],
                            "Auto-Dispatch Engine",
                            created_str,
                            "Initial synthetic assignment",
                        ),
                    )

                # Audit trail creation entry
                conn.execute(
                    """
                    INSERT INTO incident_history
                    (incident_id, incident_code, action, field_name, previous_value, new_value, details, performed_by, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        incident_id,
                        incident_code,
                        "CREATED",
                        "status",
                        None,
                        "Open",
                        f"Synthetic sample incident created ({priority} | {category})",
                        reporter,
                        created_str,
                    ),
                )

                if status in ("Resolved", "Closed") and resolved_str:
                    conn.execute(
                        """
                        INSERT INTO incident_history
                        (incident_id, incident_code, action, field_name, previous_value, new_value, details, performed_by, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            incident_id,
                            incident_code,
                            "RESOLVED",
                            "status",
                            "In Progress",
                            "Resolved",
                            resolution_notes,
                            assigned_emp["name"] if assigned_emp else "Support Team",
                            resolved_str,
                        ),
                    )
                if status == "Closed" and closed_str:
                    conn.execute(
                        """
                        INSERT INTO incident_history
                        (incident_id, incident_code, action, field_name, previous_value, new_value, details, performed_by, created_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            incident_id,
                            incident_code,
                            "CLOSED",
                            "status",
                            "Resolved",
                            "Closed",
                            "Incident verified and closed",
                            assigned_emp["name"] if assigned_emp else "Support Team",
                            closed_str,
                        ),
                    )

                if idx % 4 == 0:
                    conn.execute(
                        """
                        INSERT INTO comments (incident_id, author_name, comment_text, is_internal, created_at)
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            incident_id,
                            assigned_emp["name"] if assigned_emp else "Service Desk",
                            "Initial triage completed. Diagnostic logs attached to ticket record.",
                            1,
                            acknowledged_str or created_str,
                        ),
                    )

        self.export_sample_csv()
        logger.info("Seeded %d synthetic sample incidents.", created_count)
        return created_count

    def export_sample_csv(self) -> Path:
        """Persist current sample/live incident snapshot to data/sample_incidents.csv."""
        rows = self.execute_query(
            """
            SELECT i.*, e.name AS employee_name, d.name AS department_name
            FROM incidents i
            LEFT JOIN employees e ON i.assigned_employee_id = e.id
            LEFT JOIN departments d ON i.assigned_department_id = d.id
            ORDER BY i.created_at DESC
            """
        )
        df = pd.DataFrame(rows)
        SAMPLE_CSV_PATH.parent.mkdir(parents=True, exist_ok=True)
        df.to_csv(SAMPLE_CSV_PATH, index=False, encoding="utf-8-sig")
        return SAMPLE_CSV_PATH
