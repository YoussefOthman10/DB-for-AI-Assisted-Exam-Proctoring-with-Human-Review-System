"""
MERSAD: AI-Assisted Exam Proctoring with Human Review
Bonus Report: testing_center_booking_report.py
Owner:        Member 2 - Monitoring & Technical (Bonus Report Owner)

Implements the approved bonus deliverable: Testing Center Booking Summary Report.
  - Groups total bookings by TestingCenter.
  - Shows distribution across booking_status (Pending, Confirmed, Cancelled, Attended).
  - Supports optional Start Date and End Date filters (YYYY-MM-DD).
  - Intentionally DOES NOT calculate occupancy % or remaining seat capacity
    because TestingCenter capacity is not in the approved MERSAD schema.
"""

from __future__ import annotations

import calendar
import csv
import importlib
import os
import re
from datetime import date, datetime
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Any, Callable, Optional

import sys
import customtkinter as ctk
import pyodbc

_APP_DIR = Path(__file__).resolve().parent.parent / "03_Application"
if _APP_DIR.is_dir() and str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

try:
    from db_connection import DatabaseError as _DbError
except ImportError:
    class _DbError(Exception):
        pass

import ui_theme
from ui_theme import C

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")

REPORT_SQL = """
SELECT
    tc.center_id AS CenterID,
    tc.name AS CenterName,
    tc.location AS CenterLocation,
    COUNT(b.booking_id) AS TotalBookings,
    SUM(CASE WHEN b.booking_status = 'Pending'   THEN 1 ELSE 0 END) AS PendingCount,
    SUM(CASE WHEN b.booking_status = 'Confirmed' THEN 1 ELSE 0 END) AS ConfirmedCount,
    SUM(CASE WHEN b.booking_status = 'Cancelled' THEN 1 ELSE 0 END) AS CancelledCount,
    SUM(CASE WHEN b.booking_status = 'Attended'  THEN 1 ELSE 0 END) AS AttendedCount
FROM dbo.TestingCenter AS tc
LEFT JOIN dbo.TestingCenterBooking AS b
    ON tc.center_id = b.center_id
   AND (? IS NULL OR b.booking_time >= ?)
   AND (? IS NULL OR b.booking_time <= ?)
GROUP BY
    tc.center_id,
    tc.name,
    tc.location
ORDER BY
    TotalBookings DESC,
    tc.name ASC;
"""


def _default_get_connection() -> pyodbc.Connection:
    try:
        db_connection = importlib.import_module("db_connection")
        if hasattr(db_connection, "get_connection"):
            return db_connection.get_connection()
    except ImportError:
        pass

    driver = os.getenv("MERSAD_DB_DRIVER") or os.getenv("MERSAD_DRIVER", "ODBC Driver 18 for SQL Server")
    server = os.getenv("MERSAD_DB_SERVER") or os.getenv("MERSAD_SERVER", "localhost")
    database = os.getenv("MERSAD_DB_NAME") or os.getenv("MERSAD_DATABASE", "MERSAD_DB")
    trusted = os.getenv("MERSAD_DB_TRUSTED", "yes")
    conn_str = (
        f"DRIVER={{{driver}}};"
        f"SERVER={server};"
        f"DATABASE={database};"
        f"Trusted_Connection={trusted};"
        "Encrypt=yes;"
        "TrustServerCertificate=yes;"
    )
    return pyodbc.connect(conn_str, autocommit=False)


def _validate_date(raw: str, is_end: bool) -> Optional[str]:
    text = raw.strip()
    if not text:
        return None
    if not DATE_PATTERN.match(text):
        raise ValueError(f"Invalid date '{text}'. Use YYYY-MM-DD format.")
    datetime.strptime(text, "%Y-%m-%d")
    return f"{text} 23:59:59" if is_end else f"{text} 00:00:00"


class DatePickerPopup(ctk.CTkToplevel):
    """Lightweight themed calendar popup returning a YYYY-MM-DD date string."""

    def __init__(self, master: Any, entry: ctk.CTkEntry) -> None:
        super().__init__(master.winfo_toplevel())
        self.entry = entry
        self.title("Select Date")
        self.configure(fg_color=C.CARD_BG)
        self.resizable(False, False)
        self.transient(master.winfo_toplevel())

        initial = date.today()
        raw = entry.get().strip()
        try:
            if DATE_PATTERN.match(raw):
                initial = datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            pass

        self._selected = initial if DATE_PATTERN.match(raw) else None
        self._year = initial.year
        self._month = initial.month

        # Position right under the entry widget
        self.update_idletasks()
        x = entry.winfo_rootx()
        y = entry.winfo_rooty() + entry.winfo_height() + 4
        self.geometry(f"300x310+{max(10, x)}+{max(10, y)}")

        hdr = ctk.CTkFrame(self, fg_color="transparent")
        hdr.pack(fill="x", padx=12, pady=(10, 6))
        ui_theme.make_button(hdr, "‹", self._prev_month, variant="secondary", width=32, height=28).pack(side="left")
        self.month_lbl = ctk.CTkLabel(hdr, text="", font=ui_theme.font_bold(), text_color=C.TEXT)
        self.month_lbl.pack(side="left", expand=True)
        ui_theme.make_button(hdr, "›", self._next_month, variant="secondary", width=32, height=28).pack(side="right")

        self.grid_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.grid_frame.pack(fill="both", expand=True, padx=10, pady=2)

        foot = ctk.CTkFrame(self, fg_color="transparent")
        foot.pack(fill="x", padx=12, pady=(4, 10))
        ui_theme.make_button(foot, "Today", lambda: self._pick(date.today()), variant="primary", width=80, height=28).pack(side="left")
        ui_theme.make_button(foot, "Clear", self._clear, variant="secondary", width=80, height=28).pack(side="right")

        self.bind("<Escape>", lambda _e: self.destroy())
        self._render()
        self.grab_set()

    def _prev_month(self) -> None:
        if self._month == 1:
            self._month = 12
            self._year -= 1
        else:
            self._month -= 1
        self._render()

    def _next_month(self) -> None:
        if self._month == 12:
            self._month = 1
            self._year += 1
        else:
            self._month += 1
        self._render()

    def _render(self) -> None:
        for w in self.grid_frame.winfo_children():
            w.destroy()
        self.month_lbl.configure(text=f"{calendar.month_name[self._month]} {self._year}")
        for col, name in enumerate(["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"]):
            ctk.CTkLabel(
                self.grid_frame, text=name, width=36, font=ui_theme.font_small(), text_color=C.TEXT_MUTED
            ).grid(row=0, column=col, pady=(0, 4))
        cal = calendar.monthcalendar(self._year, self._month)
        for r_idx, week in enumerate(cal, start=1):
            for c_idx, day_num in enumerate(week):
                if day_num == 0:
                    continue
                d_obj = date(self._year, self._month, day_num)
                is_sel = self._selected == d_obj
                btn = ctk.CTkButton(
                    self.grid_frame,
                    text=str(day_num),
                    width=36,
                    height=28,
                    corner_radius=6,
                    font=ui_theme.font_small(),
                    fg_color=C.PRIMARY if is_sel else "transparent",
                    hover_color=C.PRIMARY_HOVER if is_sel else C.NAV_HOVER_BG,
                    text_color="#FFFFFF" if is_sel else C.TEXT,
                    command=lambda d=d_obj: self._pick(d),
                )
                btn.grid(row=r_idx, column=c_idx, padx=1, pady=2)

    def _pick(self, chosen: date) -> None:
        self.entry.delete(0, "end")
        self.entry.insert(0, chosen.strftime("%Y-%m-%d"))
        self.destroy()

    def _clear(self) -> None:
        self.entry.delete(0, "end")
        self.destroy()


class TestingCenterBookingReportFrame(ctk.CTkFrame):
    """GUI frame for the Testing Center Booking Summary Report."""

    COLUMNS = (
        "CenterID",
        "CenterName",
        "CenterLocation",
        "TotalBookings",
        "PendingCount",
        "ConfirmedCount",
        "CancelledCount",
        "AttendedCount",
    )

    MODULE_TITLE = "Report"

    def __init__(
        self,
        master: Any,
        get_connection: Optional[Callable[[], pyodbc.Connection]] = None,
        embedded: bool = False,
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("fg_color", "transparent" if embedded else C.APP_BG)
        super().__init__(master, **kwargs)
        self.get_connection = get_connection or _default_get_connection
        self.embedded = embedded
        self.last_rows: list[tuple[Any, ...]] = []

        self.grid_columnconfigure(0, weight=1)
        row_offset = 0
        if not embedded:
            hdr = ctk.CTkFrame(self, fg_color="transparent")
            hdr.grid(row=0, column=0, padx=16, pady=(14, 6), sticky="ew")
            hdr.grid_columnconfigure(0, weight=1)

            title = ctk.CTkLabel(
                hdr,
                text="Testing Center Booking Summary Report (Bonus Deliverable)",
                font=ui_theme.font_title(),
                text_color=C.TEXT,
            )
            title.grid(row=0, column=0, sticky="w")

            self.theme_btn = ui_theme.make_button(
                hdr,
                "☀  Light Mode" if ui_theme.get_theme() == "dark" else "🌙  Dark Mode",
                self._toggle_theme,
                variant="secondary",
                width=130,
                height=30,
            )
            self.theme_btn.grid(row=0, column=1, sticky="e")
            row_offset = 1

        self.grid_rowconfigure(row_offset + 1, weight=1)

        controls = ui_theme.card_frame(self)
        controls.grid(row=row_offset, column=0, padx=(0 if embedded else 16), pady=(4, 8), sticky="ew")

        ctk.CTkLabel(controls, text="Start Date:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).pack(
            side="left", padx=(12, 4), pady=10
        )
        self.start_entry = ui_theme.make_entry(controls, width=116, placeholder_text="YYYY-MM-DD")
        self.start_entry.pack(side="left", padx=(0, 2), pady=10)
        ui_theme.make_button(
            controls, "📅", lambda: DatePickerPopup(self, self.start_entry), variant="secondary", width=34, height=32
        ).pack(side="left", padx=(0, 10), pady=10)

        ctk.CTkLabel(controls, text="End Date:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).pack(
            side="left", padx=(0, 4), pady=10
        )
        self.end_entry = ui_theme.make_entry(controls, width=116, placeholder_text="YYYY-MM-DD")
        self.end_entry.pack(side="left", padx=(0, 2), pady=10)
        ui_theme.make_button(
            controls, "📅", lambda: DatePickerPopup(self, self.end_entry), variant="secondary", width=34, height=32
        ).pack(side="left", padx=(0, 10), pady=10)

        ui_theme.make_button(controls, "Generate Report", self.run_report, variant="primary", width=130).pack(
            side="left", padx=(2, 4), pady=10
        )
        ui_theme.make_button(controls, "Clear Filter", self._clear_filter, variant="secondary", width=98).pack(
            side="left", padx=4, pady=10
        )
        ui_theme.make_button(controls, "Export CSV", self._export_csv, variant="secondary", width=102).pack(
            side="right", padx=(4, 12), pady=10
        )
        ui_theme.make_button(controls, "Export Excel (.xlsx)", self._export_excel, variant="accent", width=148).pack(
            side="right", padx=4, pady=10
        )

        table_box = ui_theme.card_frame(self)
        table_box.grid(row=row_offset + 1, column=0, padx=(0 if embedded else 16), pady=6, sticky="nsew")
        table_box.grid_rowconfigure(0, weight=1)
        table_box.grid_columnconfigure(0, weight=1)

        ui_theme.apply_ttk_theme()
        self.tree = ttk.Treeview(
            table_box, columns=self.COLUMNS, show="headings", height=14, style="Mersad.Treeview"
        )
        ui_theme.register_tree(self.tree)
        ui_theme.autofit_columns(self.tree, list(self.COLUMNS), [])
        vsb = ttk.Scrollbar(
            table_box, orient="vertical", command=self.tree.yview, style="Mersad.Vertical.TScrollbar"
        )
        hsb = ttk.Scrollbar(
            table_box, orient="horizontal", command=self.tree.xview, style="Mersad.Horizontal.TScrollbar"
        )
        self.tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(8, 0))
        vsb.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=(8, 0))
        hsb.grid(row=1, column=0, sticky="ew", padx=(8, 0), pady=(0, 6))

        summary_card = ui_theme.card_frame(self)
        summary_card.grid(row=row_offset + 2, column=0, padx=(0 if embedded else 16), pady=(4, 6 if embedded else 14), sticky="ew")
        self.summary_label = ctk.CTkLabel(
            summary_card,
            text="Totals: Run report to load live SQL Server counts.",
            font=ui_theme.font_section(),
            text_color=C.TEXT,
        )
        self.summary_label.pack(anchor="w", padx=14, pady=(10, 2))

        scope_note = ctk.CTkLabel(
            summary_card,
            text="Scope Note: Occupancy % and remaining capacity are excluded (TestingCenter capacity is not part of the approved schema).",
            font=ui_theme.font_small(),
            text_color=C.TEXT_MUTED,
        )
        scope_note.pack(anchor="w", padx=14, pady=(0, 10))

        if embedded:
            self.run_report()

    def _toggle_theme(self) -> None:
        new_mode = ui_theme.toggle_theme()
        self.theme_btn.configure(text="☀  Light Mode" if new_mode == "dark" else "🌙  Dark Mode")

    def _clear_filter(self) -> None:
        self.start_entry.delete(0, "end")
        self.end_entry.delete(0, "end")
        self.run_report()

    def run_report(self) -> None:
        try:
            start_dt = _validate_date(self.start_entry.get(), is_end=False)
            end_dt = _validate_date(self.end_entry.get(), is_end=True)
            if start_dt and end_dt and start_dt > end_dt:
                ui_theme.show_warning(
                    self, "Start Date must be on or before End Date.", title="Validation Error"
                )
                return
        except ValueError as exc:
            ui_theme.show_warning(self, str(exc), title="Validation Error")
            return

        conn = None
        try:
            conn = self.get_connection()
            cur = conn.cursor()
            cur.execute(REPORT_SQL, (start_dt, start_dt, end_dt, end_dt))
            rows = [tuple(r) for r in cur.fetchall()]
        except (pyodbc.Error, _DbError) as exc:
            ui_theme.show_error(self, str(exc), title="Database Error")
            return
        finally:
            if conn is not None:
                conn.close()

        self.last_rows = rows
        self.tree.delete(*self.tree.get_children())
        ui_theme.autofit_columns(self.tree, list(self.COLUMNS), rows)
        ui_theme.apply_tree_tags(self.tree)
        totals = [0, 0, 0, 0, 0]
        for idx, row in enumerate(rows):
            vals = ["" if v is None else str(v) for v in row]
            tag = "even" if idx % 2 == 0 else "odd"
            self.tree.insert("", "end", values=vals, tags=(tag,))
            for j in range(5):
                totals[j] += int(row[3 + j] or 0)

        self.summary_label.configure(
            text=(
                f"Totals across {len(rows)} center(s) — "
                f"All: {totals[0]} | Pending: {totals[1]} | "
                f"Confirmed: {totals[2]} | Cancelled: {totals[3]} | Attended: {totals[4]}"
            )
        )

    def _export_excel(self) -> None:
        if not self.last_rows:
            ui_theme.show_info(self, "Run the report before exporting Excel.", title="No Data")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel files", "*.xlsx")],
            initialfile="Booking_Summary_Report.xlsx",
        )
        if not path:
            return
        try:
            self.write_excel_file(path)
        except Exception as exc:
            ui_theme.show_error(self, str(exc), title="Export Failed")
            return
        ui_theme.show_info(self, f"Saved formatted Excel report to:\n{path}", title="Export Complete")

    def write_excel_file(self, path: str | Path) -> None:
        from openpyxl import Workbook
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter

        wb = Workbook()
        ws = wb.active
        ws.title = "Booking Summary"

        # Palette inspired by MERSAD dark purple / charcoal theme
        title_fill = PatternFill("solid", fgColor="161922")
        sub_fill = PatternFill("solid", fgColor="F3F0FF")
        hdr_fill = PatternFill("solid", fgColor="3B2778")
        alt_fill = PatternFill("solid", fgColor="F8F7FC")
        total_fill = PatternFill("solid", fgColor="EDE9FE")

        thin_side = Side(style="thin", color="D1D5DB")
        med_purple = Side(style="medium", color="3B2778")
        border_cell = Border(left=thin_side, right=thin_side, top=thin_side, bottom=thin_side)
        border_total = Border(left=thin_side, right=thin_side, top=med_purple, bottom=med_purple)

        last_col = len(self.COLUMNS)
        last_col_letter = get_column_letter(last_col)

        # Row 1: Title banner
        ws.merge_cells(f"A1:{last_col_letter}1")
        t_cell = ws["A1"]
        t_cell.value = "MERSAD — Testing Center Booking Summary Report"
        t_cell.font = Font(name="Segoe UI", size=14, bold=True, color="FFFFFF")
        t_cell.fill = title_fill
        t_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[1].height = 30

        # Row 2: Filter & timestamp subtitle
        s_txt = self.start_entry.get().strip() or "All"
        e_txt = self.end_entry.get().strip() or "All"
        ws.merge_cells(f"A2:{last_col_letter}2")
        sub_cell = ws["A2"]
        sub_cell.value = (
            f"Date Filter: {s_txt} to {e_txt}   |   "
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        )
        sub_cell.font = Font(name="Segoe UI", size=10, italic=True, color="3B2778")
        sub_cell.fill = sub_fill
        sub_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[2].height = 20

        # Row 3: spacer
        ws.row_dimensions[3].height = 6

        # Row 4: Header row
        hdr_row = 4
        ws.row_dimensions[hdr_row].height = 26
        numeric_cols = {1, 4, 5, 6, 7, 8}
        for c_idx, col_name in enumerate(self.COLUMNS, start=1):
            cell = ws.cell(row=hdr_row, column=c_idx, value=col_name)
            cell.font = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")
            cell.fill = hdr_fill
            cell.border = border_cell
            cell.alignment = Alignment(
                horizontal="center" if c_idx in numeric_cols else "left",
                vertical="center",
            )

        # Data rows
        first_data_row = hdr_row + 1
        for r_offset, row in enumerate(self.last_rows):
            r_idx = first_data_row + r_offset
            ws.row_dimensions[r_idx].height = 21
            fill = alt_fill if r_offset % 2 == 1 else PatternFill("solid", fgColor="FFFFFF")
            for c_idx, val in enumerate(row, start=1):
                cell = ws.cell(row=r_idx, column=c_idx, value=val)
                cell.font = Font(name="Segoe UI", size=10, color="111827")
                cell.fill = fill
                cell.border = border_cell
                if c_idx in numeric_cols:
                    cell.alignment = Alignment(horizontal="right" if c_idx > 1 else "center", vertical="center")
                    cell.number_format = "0"
                else:
                    cell.alignment = Alignment(horizontal="left", vertical="center")

        last_data_row = first_data_row + len(self.last_rows) - 1

        # Totals row using SUM formulas
        tot_row = last_data_row + 1
        ws.row_dimensions[tot_row].height = 24
        ws.merge_cells(f"A{tot_row}:C{tot_row}")
        lbl_cell = ws.cell(row=tot_row, column=1, value=f"Totals ({len(self.last_rows)} center(s))")
        lbl_cell.font = Font(name="Segoe UI", size=10, bold=True, color="1F2937")
        lbl_cell.fill = total_fill
        lbl_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        for c_idx in range(1, 4):
            ws.cell(row=tot_row, column=c_idx).border = border_total
            ws.cell(row=tot_row, column=c_idx).fill = total_fill
        for c_idx in range(4, last_col + 1):
            col_ltr = get_column_letter(c_idx)
            cell = ws.cell(row=tot_row, column=c_idx, value=f"=SUM({col_ltr}{first_data_row}:{col_ltr}{last_data_row})")
            cell.font = Font(name="Segoe UI", size=10, bold=True, color="1F2937")
            cell.fill = total_fill
            cell.border = border_total
            cell.alignment = Alignment(horizontal="right", vertical="center")
            cell.number_format = "0"

        # Auto-adjust column widths based on header + cell content
        for c_idx, col_name in enumerate(self.COLUMNS, start=1):
            max_len = len(str(col_name))
            for row in self.last_rows:
                val = "" if row[c_idx - 1] is None else str(row[c_idx - 1])
                if len(val) > max_len:
                    max_len = len(val)
            ws.column_dimensions[get_column_letter(c_idx)].width = max(14, max_len + 5)

        # Freeze header row & enable AutoFilter
        ws.freeze_panes = f"A{first_data_row}"
        ws.auto_filter.ref = f"A{hdr_row}:{last_col_letter}{last_data_row}"
        ws.views.sheetView[0].showGridLines = True

        wb.save(str(path))

    def _export_csv(self) -> None:
        if not self.last_rows:
            messagebox.showinfo("No Data", "Run the report before exporting CSV.")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV files", "*.csv")],
            initialfile="Booking_Summary_Report.csv",
        )
        if not path:
            return
        with Path(path).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle)
            writer.writerow(self.COLUMNS)
            writer.writerows(self.last_rows)
        messagebox.showinfo("Export Complete", f"Saved report to:\n{path}")


MODULE_TITLE = "Report"


class ModuleFrame(TestingCenterBookingReportFrame):
    """Embedded wrapper so main.py opens the Bonus Report inside the main window."""

    def __init__(self, master: Any) -> None:
        super().__init__(master, embedded=True)


def main() -> None:
    ui_theme.init_theme()
    app = ctk.CTk()
    app.configure(fg_color=C.APP_BG)
    app.title("MERSAD — Testing Center Booking Summary Report")
    app.geometry("1080x580")
    frame = TestingCenterBookingReportFrame(app)
    frame.pack(fill="both", expand=True)
    app.mainloop()


if __name__ == "__main__":
    main()
