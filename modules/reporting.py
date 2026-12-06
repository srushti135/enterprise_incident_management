"""Automated Report Generation: PDF (ReportLab), Excel (OpenPyXL), and CSV / Power BI exports."""

from __future__ import annotations

import io
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from config import APP_TITLE, REPORTS_DIR
from database.db_manager import DatabaseManager
from utils.date_utils import format_duration_hours
from utils.export_utils import dataframe_to_csv_bytes, prepare_powerbi_incidents_df


class ReportingService:
    """Generates enterprise PDF executive reports, multi-sheet Excel workbooks, and CSV datasets."""

    def __init__(self, db: DatabaseManager) -> None:
        self.db = db

    @staticmethod
    def _styled_table(data: list, col_widths: Optional[list] = None) -> Table:
        table = Table(data, colWidths=col_widths, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F172A")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 9),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 7),
                    ("TOPPADDING", (0, 0), (-1, 0), 7),
                    ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
                    ("FONTSIZE", (0, 1), (-1, -1), 8),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                    ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        return table

    def generate_pdf_report(
        self,
        df: pd.DataFrame,
        kpis: Dict[str, Any],
        sla_summary: Dict[str, Any],
        team_df: pd.DataFrame,
        monthly_df: pd.DataFrame,
        organization_name: str = "Agnirva Enterprise IT Operations",
        output_path: Optional[Path] = None,
    ) -> bytes:
        """Build a comprehensive multi-section Executive PDF report using ReportLab."""
        buf = io.BytesIO()
        doc = SimpleDocTemplate(
            buf,
            pagesize=landscape(A4),
            rightMargin=0.5 * inch,
            leftMargin=0.5 * inch,
            topMargin=0.5 * inch,
            bottomMargin=0.5 * inch,
            title=f"{APP_TITLE} - Executive Report",
        )
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Heading1"],
            fontSize=18,
            textColor=colors.HexColor("#0F172A"),
            spaceAfter=4,
        )
        sub_style = ParagraphStyle(
            "ReportSub",
            parent=styles["Normal"],
            fontSize=9,
            textColor=colors.HexColor("#475569"),
            spaceAfter=12,
        )
        section_style = ParagraphStyle(
            "SectionHeading",
            parent=styles["Heading2"],
            fontSize=12,
            textColor=colors.HexColor("#0369A1"),
            spaceBefore=12,
            spaceAfter=6,
        )

        elements = []
        generated_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        elements.append(Paragraph(f"{organization_name} — Incident & SLA Executive Report", title_style))
        elements.append(
            Paragraph(
                f"Generated: {generated_str} | Records Analyzed: {kpis.get('total_incidents', 0)} | "
                f"Note: Synthetic sample records are marked in the database.",
                sub_style,
            )
        )

        # 1. Executive Summary & Total Incident Statistics
        elements.append(Paragraph("1. Executive Summary & Operational KPIs", section_style))
        kpi_rows = [
            ["Metric", "Value", "Metric", "Value"],
            [
                "Total Incidents", str(kpis.get("total_incidents", 0)),
                "SLA Compliance Rate", f"{kpis.get('sla_compliance_rate', 0.0):.2f}%",
            ],
            [
                "Open / Active Backlog", str(kpis.get("open_backlog", 0)),
                "Mean Time to Resolve (MTTR)", format_duration_hours(kpis.get("mttr_hours")),
            ],
            [
                "Resolved + Closed", str(kpis.get("resolved_incidents", 0) + kpis.get("closed_incidents", 0)),
                "Mean Time to Acknowledge (MTTA)", format_duration_hours(kpis.get("mtta_hours")),
            ],
            [
                "Critical Incidents", str(kpis.get("critical_incidents", 0)),
                "Incident Resolution Rate", f"{kpis.get('resolution_rate', 0.0):.2f}%",
            ],
            [
                "Reopened Rate", f"{kpis.get('reopened_rate', 0.0):.2f}%",
                "Avg Backlog Ticket Age", format_duration_hours(kpis.get("avg_ticket_age_hours")),
            ],
        ]
        elements.append(self._styled_table(kpi_rows, col_widths=[2.4 * inch, 1.8 * inch, 2.6 * inch, 1.8 * inch]))
        elements.append(Spacer(1, 10))

        # 2. SLA Compliance & Priority Analysis
        elements.append(Paragraph("2. SLA Compliance Summary & Priority Analysis", section_style))
        pb = sla_summary.get("priority_breakdown", pd.DataFrame())
        if pb is not None and not pb.empty:
            prio_data = [["Priority", "Total", "Compliant", "Breached", "Approaching", "Compliance %", "Avg Elapsed (hrs)"]]
            for _, row in pb.iterrows():
                prio_data.append(
                    [
                        str(row["priority"]),
                        str(int(row["total"])),
                        str(int(row["compliant"])),
                        str(int(row["breached"])),
                        str(int(row["approaching"])),
                        f"{float(row['compliance_pct']):.1f}%",
                        f"{float(row['avg_elapsed_hours']):.2f}",
                    ]
                )
            elements.append(self._styled_table(prio_data))
        elements.append(Spacer(1, 10))

        # 3. Team Performance
        elements.append(Paragraph("3. Support Team Performance", section_style))
        if team_df is not None and not team_df.empty:
            team_data = [["Support Team", "Active Engineers", "Total Tickets", "Active Backlog", "Resolved", "Breached", "SLA %", "Avg Res (hrs)"]]
            for _, row in team_df.iterrows():
                team_data.append(
                    [
                        str(row["support_team"]),
                        str(int(row["active_engineers"])),
                        str(int(row["total_incidents"])),
                        str(int(row["active_backlog"])),
                        str(int(row["resolved_incidents"])),
                        str(int(row["breached_incidents"])),
                        f"{float(row['sla_compliance_pct']):.1f}%",
                        f"{row['avg_resolution_hours']:.2f}" if pd.notna(row["avg_resolution_hours"]) else "—",
                    ]
                )
            elements.append(self._styled_table(team_data))
        elements.append(Spacer(1, 10))

        # 4. Overdue / Active Breached Incidents
        elements.append(Paragraph("4. Overdue & Active Breached Incidents (Top 15)", section_style))
        if df is not None and not df.empty and "is_overdue" in df.columns:
            overdue_df = df[df["is_overdue"] == True].sort_values("remaining_hours", ascending=True).head(15)
        else:
            overdue_df = pd.DataFrame()

        if not overdue_df.empty:
            od_data = [["Incident ID", "Title", "Priority", "Status", "Assignee", "Created", "Due At", "Overdue By (hrs)"]]
            for _, row in overdue_df.iterrows():
                od_data.append(
                    [
                        str(row["incident_code"]),
                        str(row["title"])[:42],
                        str(row["priority"]),
                        str(row["status"]),
                        str(row.get("employee_name") or "Unassigned"),
                        str(row["created_at"])[:16],
                        str(row["due_at"])[:16],
                        f"{abs(float(row['remaining_hours'])):.1f}",
                    ]
                )
            elements.append(self._styled_table(od_data))
        else:
            elements.append(Paragraph("No active overdue incidents in the selected scope.", styles["Normal"]))
        elements.append(Spacer(1, 10))

        # 5. Monthly Trends
        elements.append(Paragraph("5. Monthly Incident & SLA Trends", section_style))
        if monthly_df is not None and not monthly_df.empty:
            m_data = [["Month", "Total Incidents", "Resolved", "Breached", "SLA Compliance %", "Avg MTTR (hrs)"]]
            for _, row in monthly_df.iterrows():
                m_data.append(
                    [
                        str(row["month"]),
                        str(int(row["total_incidents"])),
                        str(int(row["resolved_incidents"])),
                        str(int(row["breached_incidents"])),
                        f"{float(row['sla_compliance_pct']):.1f}%",
                        f"{row['avg_mttr_hours']:.2f}" if pd.notna(row["avg_mttr_hours"]) else "—",
                    ]
                )
            elements.append(self._styled_table(m_data))

        doc.build(elements)
        pdf_bytes = buf.getvalue()

        if output_path is not None:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(pdf_bytes)
        return pdf_bytes

    def generate_excel_report(
        self,
        df: pd.DataFrame,
        kpis: Dict[str, Any],
        sla_summary: Dict[str, Any],
        emp_df: pd.DataFrame,
        team_df: pd.DataFrame,
        output_path: Optional[Path] = None,
    ) -> bytes:
        """Build a styled 4-sheet Excel workbook using OpenPyXL."""
        wb = openpyxl.Workbook()
        header_fill = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
        header_font = Font(color="FFFFFF", bold=True, size=10)
        alt_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")

        def write_df_sheet(ws, frame: pd.DataFrame, title: str) -> None:
            ws.title = title
            if frame is None or frame.empty:
                ws.append(["No records available"])
                return
            cols = list(frame.columns)
            ws.append(cols)
            for col_idx in range(1, len(cols) + 1):
                cell = ws.cell(row=1, column=col_idx)
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
            for r_idx, row in enumerate(frame.itertuples(index=False), start=2):
                clean_row = [("" if pd.isna(v) else v) for v in row]
                ws.append(clean_row)
                if r_idx % 2 == 1:
                    for c_idx in range(1, len(cols) + 1):
                        ws.cell(row=r_idx, column=c_idx).fill = alt_fill
            ws.freeze_panes = "A2"
            for col_idx, col_name in enumerate(cols, start=1):
                max_len = max(
                    [len(str(col_name))]
                    + [len(str(ws.cell(row=r, column=col_idx).value or "")) for r in range(2, min(len(frame) + 2, 100))]
                )
                ws.column_dimensions[get_column_letter(col_idx)].width = min(max(max_len + 4, 12), 45)

        # Sheet 1: Incident Register
        ws_reg = wb.active
        reg_df = prepare_powerbi_incidents_df(df)
        write_df_sheet(ws_reg, reg_df, "Incident Register")

        # Sheet 2: SLA Analysis
        ws_sla = wb.create_sheet()
        pb = sla_summary.get("priority_breakdown", pd.DataFrame())
        write_df_sheet(ws_sla, pb, "SLA Analysis")

        # Sheet 3: Employee Performance
        ws_emp = wb.create_sheet()
        write_df_sheet(ws_emp, emp_df, "Employee Performance")

        # Sheet 4: KPI Summary & Team Summary
        ws_kpi = wb.create_sheet()
        kpi_table = pd.DataFrame(
            [
                {"KPI": "Total Incidents", "Value": kpis.get("total_incidents", 0)},
                {"KPI": "Open Backlog", "Value": kpis.get("open_backlog", 0)},
                {"KPI": "Resolved Incidents", "Value": kpis.get("resolved_incidents", 0)},
                {"KPI": "Closed Incidents", "Value": kpis.get("closed_incidents", 0)},
                {"KPI": "Critical Incidents", "Value": kpis.get("critical_incidents", 0)},
                {"KPI": "SLA Compliance Rate (%)", "Value": kpis.get("sla_compliance_rate", 0.0)},
                {"KPI": "Incident Resolution Rate (%)", "Value": kpis.get("resolution_rate", 0.0)},
                {"KPI": "Reopened Incident Rate (%)", "Value": kpis.get("reopened_rate", 0.0)},
                {"KPI": "MTTR (Hours)", "Value": kpis.get("mttr_hours")},
                {"KPI": "MTTA (Hours)", "Value": kpis.get("mtta_hours")},
                {"KPI": "Avg Backlog Ticket Age (Hours)", "Value": kpis.get("avg_ticket_age_hours")},
                {"KPI": "Monthly Incident Growth (%)", "Value": kpis.get("monthly_growth_pct")},
            ]
        )
        write_df_sheet(ws_kpi, kpi_table, "KPI Summary")

        if team_df is not None and not team_df.empty:
            ws_team = wb.create_sheet()
            write_df_sheet(ws_team, team_df, "Team Performance")

        buf = io.BytesIO()
        wb.save(buf)
        xlsx_bytes = buf.getvalue()
        if output_path is not None:
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_bytes(xlsx_bytes)
        return xlsx_bytes

    def export_powerbi_bundle(self, df: pd.DataFrame) -> Dict[str, bytes]:
        """Return clean Power BI fact & dimension CSV byte payloads."""
        inc_fact = prepare_powerbi_incidents_df(df)
        emps = pd.DataFrame(
            self.db.execute_query(
                "SELECT id AS employee_id, employee_code, name AS employee_name, email, department_id, designation, support_team, active_status FROM employees"
            )
        )
        depts = pd.DataFrame(
            self.db.execute_query("SELECT id AS department_id, name AS department_name, code AS department_code, lead_name FROM departments")
        )
        sla = pd.DataFrame(
            self.db.execute_query("SELECT id AS rule_id, priority, target_hours, warning_threshold_pct FROM sla_rules")
        )
        return {
            "incidents_fact.csv": dataframe_to_csv_bytes(inc_fact),
            "employees_dim.csv": dataframe_to_csv_bytes(emps),
            "departments_dim.csv": dataframe_to_csv_bytes(depts),
            "sla_rules_dim.csv": dataframe_to_csv_bytes(sla),
        }

    @staticmethod
    def default_report_path(filename: str) -> Path:
        REPORTS_DIR.mkdir(parents=True, exist_ok=True)
        return REPORTS_DIR / filename
