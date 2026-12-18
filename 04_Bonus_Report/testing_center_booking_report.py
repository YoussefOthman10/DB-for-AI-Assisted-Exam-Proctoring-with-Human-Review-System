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
        super().__init__(master, **kwargs)
        self.get_connection = get_connection or _default_get_connection
        self.last_rows: list[tuple[Any, ...]] = []

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        title = ctk.CTkLabel(
            self,
            text="Testing Center Booking Summary Report (Bonus Deliverable)",
            font=ctk.CTkFont(size=20, weight="bold"),
        )
        title.grid(row=0, column=0, padx=16, pady=(12, 6), sticky="w")

        controls = ctk.CTkFrame(self)
        controls.grid(row=1, column=0, padx=16, pady=6, sticky="ew")

        ctk.CTkLabel(controls, text="Start Date (YYYY-MM-DD):").pack(side="left", padx=6, pady=8)
        self.start_entry = ctk.CTkEntry(controls, width=130, placeholder_text="Optional")
        self.start_entry.pack(side="left", padx=6, pady=8)

        ctk.CTkLabel(controls, text="End Date (YYYY-MM-DD):").pack(side="left", padx=6, pady=8)
        self.end_entry = ctk.CTkEntry(controls, width=130, placeholder_text="Optional")
        self.end_entry.pack(side="left", padx=6, pady=8)

        ctk.CTkButton(controls, text="Generate Report", command=self.run_report).pack(
            side="left", padx=8, pady=8
        )
        ctk.CTkButton(controls, text="Clear Filter", command=self._clear_filter).pack(
            side="left", padx=4, pady=8
        )
        ctk.CTkButton(controls, text="Export CSV", command=self._export_csv).pack(
            side="right", padx=8, pady=8
        )

        table_box = ctk.CTkFrame(self)
        table_box.grid(row=2, column=0, padx=16, pady=6, sticky="nsew")
        table_box.grid_rowconfigure(0, weight=1)
        table_box.grid_columnconfigure(0, weight=1)

        self.tree = ttk.Treeview(table_box, columns=self.COLUMNS, show="headings", height=14)
        for col in self.COLUMNS:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=120, anchor="w")
        vsb = ttk.Scrollbar(table_box, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")

        self.summary_label = ctk.CTkLabel(
            self,
            text="Totals: Run report to load live SQL Server counts.",
            font=ctk.CTkFont(size=13, weight="bold"),
        )
        self.summary_label.grid(row=3, column=0, padx=16, pady=(4, 2), sticky="w")

        scope_note = ctk.CTkLabel(
            self,
            text="Scope Note: Occupancy % and remaining capacity are excluded (TestingCenter capacity is not part of the approved schema).",
            text_color="#9AA5B1",
        )
        scope_note.grid(row=4, column=0, padx=16, pady=(0, 12), sticky="w")

    def _clear_filter(self) -> None:
        self.start_entry.delete(0, "end")
        self.end_entry.delete(0, "end")
        self.run_report()

    def run_report(self) -> None:
        try:
            start_dt = _validate_date(self.start_entry.get(), is_end=False)
            end_dt = _validate_date(self.end_entry.get(), is_end=True)
            if start_dt and end_dt and start_dt > end_dt:
                messagebox.showwarning(
                    "Validation Error", "Start Date must be on or before End Date."
                )
                return
        except ValueError as exc:
            messagebox.showwarning("Validation Error", str(exc))
            return

        conn = None
        try:
            conn = self.get_connection()
            cur = conn.cursor()
            cur.execute(REPORT_SQL, (start_dt, start_dt, end_dt, end_dt))
            rows = [tuple(r) for r in cur.fetchall()]
        except (pyodbc.Error, _DbError) as exc:
            messagebox.showerror("Database Error", str(exc))
            return
        finally:
            if conn is not None:
                conn.close()

        self.last_rows = rows
        self.tree.delete(*self.tree.get_children())
        totals = [0, 0, 0, 0, 0]
        for row in rows:
            self.tree.insert("", "end", values=["" if v is None else str(v) for v in row])
            for idx in range(5):
                totals[idx] += int(row[3 + idx] or 0)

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
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    app = ctk.CTk()
    app.title("MERSAD — Testing Center Booking Summary Report")
    app.geometry("1040x560")
    frame = TestingCenterBookingReportFrame(app)
    frame.pack(fill="both", expand=True)
    app.mainloop()


if __name__ == "__main__":
    main()
