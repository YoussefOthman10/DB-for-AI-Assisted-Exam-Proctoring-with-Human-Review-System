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

import csv
import importlib
import os
import re
from datetime import datetime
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

    def __init__(
        self,
        master: Any,
        get_connection: Optional[Callable[[], pyodbc.Connection]] = None,
        **kwargs: Any,
    ) -> None:
        kwargs.setdefault("fg_color", C.APP_BG)
        super().__init__(master, **kwargs)
        self.get_connection = get_connection or _default_get_connection
        self.last_rows: list[tuple[Any, ...]] = []

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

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

        controls = ui_theme.card_frame(self)
        controls.grid(row=1, column=0, padx=16, pady=6, sticky="ew")

        ctk.CTkLabel(controls, text="Start Date (YYYY-MM-DD):", font=ui_theme.font_body(), text_color=C.TEXT_SEC).pack(
            side="left", padx=(12, 6), pady=10
        )
        self.start_entry = ui_theme.make_entry(controls, width=130, placeholder_text="Optional")
        self.start_entry.pack(side="left", padx=6, pady=10)

        ctk.CTkLabel(controls, text="End Date (YYYY-MM-DD):", font=ui_theme.font_body(), text_color=C.TEXT_SEC).pack(
            side="left", padx=6, pady=10
        )
        self.end_entry = ui_theme.make_entry(controls, width=130, placeholder_text="Optional")
        self.end_entry.pack(side="left", padx=6, pady=10)

        ui_theme.make_button(controls, "Generate Report", self.run_report, variant="primary").pack(
            side="left", padx=8, pady=10
        )
        ui_theme.make_button(controls, "Clear Filter", self._clear_filter, variant="secondary").pack(
            side="left", padx=4, pady=10
        )
        ui_theme.make_button(controls, "Export CSV", self._export_csv, variant="accent").pack(
            side="right", padx=12, pady=10
        )

        table_box = ui_theme.card_frame(self)
        table_box.grid(row=2, column=0, padx=16, pady=6, sticky="nsew")
        table_box.grid_rowconfigure(0, weight=1)
        table_box.grid_columnconfigure(0, weight=1)

        ui_theme.apply_ttk_theme()
        self.tree = ttk.Treeview(
            table_box, columns=self.COLUMNS, show="headings", height=14, style="Mersad.Treeview"
        )
        ui_theme.register_tree(self.tree)
        for col in self.COLUMNS:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120, anchor="w")
        vsb = ttk.Scrollbar(
            table_box, orient="vertical", command=self.tree.yview, style="Mersad.Vertical.TScrollbar"
        )
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=8)
        vsb.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=8)

        summary_card = ui_theme.card_frame(self)
        summary_card.grid(row=3, column=0, padx=16, pady=(4, 14), sticky="ew")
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
