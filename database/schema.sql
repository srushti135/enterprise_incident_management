-- Enterprise Incident Management & SLA Analytics System
-- Relational SQLite Schema with Foreign Keys, Constraints, and Indexes

PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    code TEXT NOT NULL UNIQUE,
    lead_name TEXT,
    description TEXT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    employee_code TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    department_id INTEGER NOT NULL,
    designation TEXT NOT NULL,
    support_team TEXT NOT NULL,
    active_status INTEGER NOT NULL DEFAULT 1 CHECK (active_status IN (0, 1)),
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON UPDATE CASCADE ON DELETE RESTRICT
);

CREATE TABLE IF NOT EXISTS sla_rules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    priority TEXT NOT NULL UNIQUE CHECK (priority IN ('Critical', 'High', 'Medium', 'Low')),
    target_hours REAL NOT NULL CHECK (target_hours > 0),
    warning_threshold_pct REAL NOT NULL DEFAULT 75.0 CHECK (warning_threshold_pct > 0 AND warning_threshold_pct <= 100),
    business_hours_only INTEGER NOT NULL DEFAULT 0 CHECK (business_hours_only IN (0, 1)),
    description TEXT,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS incidents (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL,
    priority TEXT NOT NULL CHECK (priority IN ('Critical', 'High', 'Medium', 'Low')),
    status TEXT NOT NULL CHECK (status IN ('Open', 'In Progress', 'Pending', 'Resolved', 'Closed')),
    reporter_name TEXT NOT NULL,
    assigned_employee_id INTEGER,
    assigned_department_id INTEGER,
    support_team TEXT,
    created_at TEXT NOT NULL,
    acknowledged_at TEXT,
    due_at TEXT NOT NULL,
    resolved_at TEXT,
    closed_at TEXT,
    updated_at TEXT NOT NULL,
    resolution_notes TEXT,
    reopen_count INTEGER NOT NULL DEFAULT 0 CHECK (reopen_count >= 0),
    is_synthetic INTEGER NOT NULL DEFAULT 0 CHECK (is_synthetic IN (0, 1)),
    FOREIGN KEY (assigned_employee_id) REFERENCES employees(id) ON UPDATE CASCADE ON DELETE SET NULL,
    FOREIGN KEY (assigned_department_id) REFERENCES departments(id) ON UPDATE CASCADE ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS incident_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER,
    incident_code TEXT NOT NULL,
    action TEXT NOT NULL,
    field_name TEXT,
    previous_value TEXT,
    new_value TEXT,
    details TEXT,
    performed_by TEXT NOT NULL DEFAULT 'System',
    created_at TEXT NOT NULL,
    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON UPDATE CASCADE ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS incident_assignments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER NOT NULL,
    employee_id INTEGER,
    department_id INTEGER,
    assigned_by TEXT NOT NULL DEFAULT 'System',
    assigned_at TEXT NOT NULL,
    unassigned_at TEXT,
    notes TEXT,
    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON UPDATE CASCADE ON DELETE CASCADE,
    FOREIGN KEY (employee_id) REFERENCES employees(id) ON UPDATE CASCADE ON DELETE SET NULL,
    FOREIGN KEY (department_id) REFERENCES departments(id) ON UPDATE CASCADE ON DELETE SET NULL
);

CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    incident_id INTEGER NOT NULL,
    author_name TEXT NOT NULL,
    comment_text TEXT NOT NULL,
    is_internal INTEGER NOT NULL DEFAULT 0 CHECK (is_internal IN (0, 1)),
    created_at TEXT NOT NULL,
    FOREIGN KEY (incident_id) REFERENCES incidents(id) ON UPDATE CASCADE ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS application_settings (
    setting_key TEXT PRIMARY KEY,
    setting_value TEXT NOT NULL,
    description TEXT,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_employees_dept ON employees(department_id);
CREATE INDEX IF NOT EXISTS idx_employees_team ON employees(support_team);
CREATE INDEX IF NOT EXISTS idx_incidents_code ON incidents(incident_code);
CREATE INDEX IF NOT EXISTS idx_incidents_priority ON incidents(priority);
CREATE INDEX IF NOT EXISTS idx_incidents_status ON incidents(status);
CREATE INDEX IF NOT EXISTS idx_incidents_category ON incidents(category);
CREATE INDEX IF NOT EXISTS idx_incidents_created_at ON incidents(created_at);
CREATE INDEX IF NOT EXISTS idx_incidents_due_at ON incidents(due_at);
CREATE INDEX IF NOT EXISTS idx_incidents_employee ON incidents(assigned_employee_id);
CREATE INDEX IF NOT EXISTS idx_incidents_dept ON incidents(assigned_department_id);
CREATE INDEX IF NOT EXISTS idx_history_incident_id ON incident_history(incident_id);
CREATE INDEX IF NOT EXISTS idx_history_created_at ON incident_history(created_at);
CREATE INDEX IF NOT EXISTS idx_assignments_incident ON incident_assignments(incident_id);
CREATE INDEX IF NOT EXISTS idx_comments_incident ON comments(incident_id);
