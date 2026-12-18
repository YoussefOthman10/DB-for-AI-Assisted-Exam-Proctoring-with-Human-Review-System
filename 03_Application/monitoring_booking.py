"""
MERSAD: AI-Assisted Exam Proctoring with Human Review
Module: monitoring_booking.py
Owner:  Member 2 - Monitoring & Technical

Provides the CustomTkinter + pyodbc GUI frame (MonitoringBookingFrame) for:
  - Testing Center Management (SELECT, INSERT, DELETE)
  - Testing Center Bookings (SELECT, 5-table JOIN view, INSERT, DELETE)
  - System Checks (SELECT/JOIN, INSERT, DELETE)
  - Exam Monitoring Views (IdentityVerification, Disconnection with derived
    duration_minutes, Recording URIs, AIEvent evidence flags, plus Q01-Q03)

Integration:
  Exposes MODULE_TITLE and ModuleFrame (alias of MonitoringBookingFrame) so it
  plugs directly into Member 1's main.py and db_connection.py.
  Also runnable standalone using environment variables (or Member 1 defaults):
      MERSAD_DB_DRIVER / MERSAD_DRIVER (default: ODBC Driver 18 for SQL Server)
      MERSAD_DB_SERVER / MERSAD_SERVER (default: localhost)
      MERSAD_DB_NAME / MERSAD_DATABASE (default: MERSAD_DB)
      MERSAD_DB_TRUSTED                (default: yes)
"""

from __future__ import annotations

import importlib
import os
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable, Iterable, Optional, Sequence

import customtkinter as ctk
import pyodbc

try:
    from db_connection import DatabaseError as _DbError
except ImportError:
    class _DbError(Exception):
        pass

MODULE_TITLE = "Monitoring & Bookings"

BOOKING_STATUSES = ("Pending", "Confirmed", "Cancelled", "Attended")
CAM_MIC_STATUSES = ("Pass", "Fail", "N/A")
BROWSER_STATUSES = ("Pass", "Fail")
NETWORK_STATUSES = ("Pass", "Weak", "Fail")
OVERALL_RESULTS = ("Pass", "Warning", "Fail")


def _default_get_connection() -> pyodbc.Connection:
    """Resolve db_connection.get_connection if present, else use env settings."""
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


class MonitoringBookingFrame(ctk.CTkFrame):
    """Member 2 GUI Module: Testing Centers, Bookings, System Checks, Monitoring."""

    def __init__(
        self,
        master: Any,
        get_connection: Optional[Callable[[], pyodbc.Connection]] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(master, **kwargs)
        self.get_connection = get_connection or _default_get_connection

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkLabel(
            self,
            text="Member 2: Monitoring & Testing Center Management",
            font=ctk.CTkFont(size=20, weight="bold"),
        )
        header.grid(row=0, column=0, padx=16, pady=(12, 6), sticky="w")

        self.tabs = ctk.CTkTabview(self)
        self.tabs.grid(row=1, column=0, padx=16, pady=(0, 14), sticky="nsew")

        self.tab_centers = self.tabs.add("Testing Centers")
        self.tab_bookings = self.tabs.add("Bookings")
        self.tab_checks = self.tabs.add("System Checks")
        self.tab_monitoring = self.tabs.add("Monitoring & Q01-Q03")

        self._build_centers_tab()
        self._build_bookings_tab()
        self._build_checks_tab()
        self._build_monitoring_tab()

    # ------------------------------------------------------------------
    # Database helpers (parameterized queries + commit/rollback)
    # ------------------------------------------------------------------
    def _fetch_rows(
        self, sql: str, params: Sequence[Any] = ()
    ) -> tuple[list[str], list[tuple[Any, ...]]]:
        conn = None
        try:
            conn = self.get_connection()
            cur = conn.cursor()
            if params:
                cur.execute(sql, tuple(params))
            else:
                cur.execute(sql)
            columns = [desc[0] for desc in cur.description] if cur.description else []
            rows = [tuple(r) for r in cur.fetchall()]
            return columns, rows
        except (pyodbc.Error, _DbError) as exc:
            messagebox.showerror("Database Query Error", str(exc))
            return [], []
        finally:
            if conn is not None:
                conn.close()

    def _execute_write(
        self, sql: str, params: Sequence[Any], success_msg: str
    ) -> Optional[int]:
        conn = None
        try:
            conn = self.get_connection()
            cur = conn.cursor()
            cur.execute(sql, params)
            affected = cur.rowcount
            conn.commit()
            messagebox.showinfo("Success", f"{success_msg} (Rows affected: {affected})")
            return affected
        except (pyodbc.Error, _DbError) as exc:
            if conn is not None:
                try:
                    conn.rollback()
                except pyodbc.Error:
                    pass
            messagebox.showerror("Database Write Error", str(exc))
            return None
        finally:
            if conn is not None:
                conn.close()

    @staticmethod
    def _build_tree(
        parent: Any, columns: Sequence[str], height: int = 10
    ) -> ttk.Treeview:
        container = ctk.CTkFrame(parent)
        container.pack(fill="both", expand=True, padx=10, pady=8)

        tree = ttk.Treeview(
            container, columns=columns, show="headings", height=height
        )
        vsb = ttk.Scrollbar(container, orient="vertical", command=tree.yview)
        hsb = ttk.Scrollbar(container, orient="horizontal", command=tree.xview)
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=130, anchor="w")

        tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)
        return tree

    @staticmethod
    def _populate_tree(
        tree: ttk.Treeview,
        columns: Sequence[str],
        rows: Iterable[tuple[Any, ...]],
    ) -> None:
        tree.delete(*tree.get_children())
        if columns:
            tree["columns"] = columns
            for col in columns:
                tree.heading(col, text=col)
                tree.column(col, width=130, anchor="w")
        for row in rows:
            cleaned = ["" if val is None else str(val) for val in row]
            tree.insert("", "end", values=cleaned)

    @staticmethod
    def _parse_positive_int(raw: str, field_name: str) -> Optional[int]:
        text = raw.strip()
        if not text.isdigit() or int(text) <= 0:
            messagebox.showwarning(
                "Validation Error", f"{field_name} must be a positive integer."
            )
            return None
        return int(text)

    # ------------------------------------------------------------------
    # Tab 1: Testing Centers (SELECT, INSERT, DELETE)
    # ------------------------------------------------------------------
    def _build_centers_tab(self) -> None:
        form = ctk.CTkFrame(self.tab_centers)
        form.pack(fill="x", padx=10, pady=8)

        ctk.CTkLabel(form, text="Center Name:").grid(row=0, column=0, padx=6, pady=6)
        self.tc_name_entry = ctk.CTkEntry(form, width=220, placeholder_text="e.g. NIU Lab C")
        self.tc_name_entry.grid(row=0, column=1, padx=6, pady=6)

        ctk.CTkLabel(form, text="Location:").grid(row=0, column=2, padx=6, pady=6)
        self.tc_loc_entry = ctk.CTkEntry(form, width=260, placeholder_text="Building / Room")
        self.tc_loc_entry.grid(row=0, column=3, padx=6, pady=6)

        ctk.CTkButton(form, text="Add Center (INSERT)", command=self._insert_center).grid(
            row=0, column=4, padx=6, pady=6
        )

        ctk.CTkLabel(form, text="Delete Center ID:").grid(row=1, column=0, padx=6, pady=6)
        self.tc_delete_id = ctk.CTkEntry(form, width=120, placeholder_text="center_id")
        self.tc_delete_id.grid(row=1, column=1, padx=6, pady=6, sticky="w")

        ctk.CTkButton(
            form,
            text="Delete Center (DELETE)",
            fg_color="#B23B3B",
            hover_color="#8E2D2D",
            command=self._delete_center,
        ).grid(row=1, column=2, padx=6, pady=6, sticky="w")

        ctk.CTkButton(form, text="Refresh List (SELECT)", command=self.load_centers).grid(
            row=1, column=4, padx=6, pady=6
        )

        self.centers_tree = self._build_tree(
            self.tab_centers, ("center_id", "name", "location"), height=12
        )

    def load_centers(self) -> None:
        cols, rows = self._fetch_rows(
            "SELECT center_id, name, location FROM dbo.TestingCenter ORDER BY center_id;"
        )
        self._populate_tree(self.centers_tree, cols, rows)

    def _insert_center(self) -> None:
        name = self.tc_name_entry.get().strip()
        location = self.tc_loc_entry.get().strip()
        if not name or not location:
            messagebox.showwarning("Validation Error", "Center name and location are required.")
            return
        affected = self._execute_write(
            "INSERT INTO dbo.TestingCenter (name, location) VALUES (?, ?);",
            (name, location),
            f"Testing Center '{name}' created.",
        )
        if affected:
            self.tc_name_entry.delete(0, tk.END)
            self.tc_loc_entry.delete(0, tk.END)
            self.load_centers()

    def _delete_center(self) -> None:
        cid = self._parse_positive_int(self.tc_delete_id.get(), "Center ID")
        if cid is None:
            return
        if not messagebox.askyesno(
            "Confirm Delete",
            f"Delete TestingCenter where center_id = {cid}?\n(Fails safely if bookings reference it.)",
        ):
            return
        affected = self._execute_write(
            "DELETE FROM dbo.TestingCenter WHERE center_id = ?;",
            (cid,),
            f"Deleted TestingCenter {cid}.",
        )
        if affected == 0:
            messagebox.showinfo("Not Found", f"No TestingCenter found with center_id = {cid}.")
        if affected is not None:
            self.load_centers()

    # ------------------------------------------------------------------
    # Tab 2: Testing Center Bookings (SELECT, JOIN, INSERT, DELETE)
    # ------------------------------------------------------------------
    def _build_bookings_tab(self) -> None:
        form = ctk.CTkFrame(self.tab_bookings)
        form.pack(fill="x", padx=10, pady=8)

        ctk.CTkLabel(form, text="Student ID:").grid(row=0, column=0, padx=5, pady=5)
        self.bk_student_id = ctk.CTkEntry(form, width=90)
        self.bk_student_id.grid(row=0, column=1, padx=5, pady=5)

        ctk.CTkLabel(form, text="Exam ID:").grid(row=0, column=2, padx=5, pady=5)
        self.bk_exam_id = ctk.CTkEntry(form, width=90)
        self.bk_exam_id.grid(row=0, column=3, padx=5, pady=5)

        ctk.CTkLabel(form, text="Center ID:").grid(row=0, column=4, padx=5, pady=5)
        self.bk_center_id = ctk.CTkEntry(form, width=90)
        self.bk_center_id.grid(row=0, column=5, padx=5, pady=5)

        ctk.CTkLabel(form, text="Seat #:").grid(row=0, column=6, padx=5, pady=5)
        self.bk_seat = ctk.CTkEntry(form, width=90, placeholder_text="A-05")
        self.bk_seat.grid(row=0, column=7, padx=5, pady=5)

        ctk.CTkLabel(form, text="Status:").grid(row=1, column=0, padx=5, pady=5)
        self.bk_status = ctk.CTkOptionMenu(form, values=list(BOOKING_STATUSES))
        self.bk_status.set("Pending")
        self.bk_status.grid(row=1, column=1, columnspan=2, padx=5, pady=5, sticky="w")

        ctk.CTkButton(form, text="Create Booking (INSERT)", command=self._insert_booking).grid(
            row=1, column=3, columnspan=2, padx=5, pady=5
        )

        ctk.CTkLabel(form, text="Delete Booking ID:").grid(row=1, column=5, padx=5, pady=5)
        self.bk_delete_id = ctk.CTkEntry(form, width=90)
        self.bk_delete_id.grid(row=1, column=6, padx=5, pady=5)

        ctk.CTkButton(
            form,
            text="Delete Booking (DELETE)",
            fg_color="#B23B3B",
            hover_color="#8E2D2D",
            command=self._delete_booking,
        ).grid(row=1, column=7, padx=5, pady=5)

        btns = ctk.CTkFrame(self.tab_bookings)
        btns.pack(fill="x", padx=10, pady=(0, 4))
        ctk.CTkButton(btns, text="Raw Bookings (SELECT)", command=self.load_bookings_raw).pack(
            side="left", padx=6, pady=4
        )
        ctk.CTkButton(
            btns,
            text="Booking Details (5-Table JOIN)",
            command=self.load_bookings_joined,
        ).pack(side="left", padx=6, pady=4)

        self.bookings_tree = self._build_tree(
            self.tab_bookings,
            ("booking_id", "student_id", "exam_id", "center_id", "booking_time", "booking_status", "seat_number"),
            height=11,
        )

    def load_bookings_raw(self) -> None:
        cols, rows = self._fetch_rows(
            """
            SELECT booking_id, student_id, exam_id, center_id,
                   booking_time, booking_status, seat_number
            FROM dbo.TestingCenterBooking
            ORDER BY booking_id DESC;
            """
        )
        self._populate_tree(self.bookings_tree, cols, rows)

    def load_bookings_joined(self) -> None:
        cols, rows = self._fetch_rows(
            """
            SELECT
                b.booking_id,
                s.name AS student_name,
                c.course_id,
                c.title AS course_title,
                e.exam_date,
                tc.name AS center_name,
                b.seat_number,
                b.booking_status,
                b.booking_time
            FROM dbo.TestingCenterBooking AS b
            INNER JOIN dbo.Student AS s ON b.student_id = s.student_id
            INNER JOIN dbo.Exam AS e ON b.exam_id = e.exam_id
            INNER JOIN dbo.Course AS c ON e.course_id = c.course_id
            INNER JOIN dbo.TestingCenter AS tc ON b.center_id = tc.center_id
            ORDER BY b.booking_id DESC;
            """
        )
        self._populate_tree(self.bookings_tree, cols, rows)

    def _insert_booking(self) -> None:
        sid = self._parse_positive_int(self.bk_student_id.get(), "Student ID")
        eid = self._parse_positive_int(self.bk_exam_id.get(), "Exam ID")
        cid = self._parse_positive_int(self.bk_center_id.get(), "Center ID")
        seat = self.bk_seat.get().strip()
        status = self.bk_status.get()
        if sid is None or eid is None or cid is None:
            return
        if not seat:
            messagebox.showwarning("Validation Error", "Seat number is required.")
            return
        affected = self._execute_write(
            """
            INSERT INTO dbo.TestingCenterBooking
                (student_id, exam_id, center_id, booking_status, seat_number)
            VALUES (?, ?, ?, ?, ?);
            """,
            (sid, eid, cid, status, seat),
            f"Booking created for seat '{seat}'.",
        )
        if affected:
            self.bk_seat.delete(0, tk.END)
            self.load_bookings_joined()

    def _delete_booking(self) -> None:
        bid = self._parse_positive_int(self.bk_delete_id.get(), "Booking ID")
        if bid is None:
            return
        if not messagebox.askyesno(
            "Confirm Delete", f"Delete TestingCenterBooking where booking_id = {bid}?"
        ):
            return
        affected = self._execute_write(
            "DELETE FROM dbo.TestingCenterBooking WHERE booking_id = ?;",
            (bid,),
            f"Deleted TestingCenterBooking {bid}.",
        )
        if affected == 0:
            messagebox.showinfo("Not Found", f"No booking found with booking_id = {bid}.")
        if affected is not None:
            self.load_bookings_joined()

    # ------------------------------------------------------------------
    # Tab 3: System Checks (SELECT/JOIN, INSERT, DELETE)
    # ------------------------------------------------------------------
    def _build_checks_tab(self) -> None:
        form = ctk.CTkFrame(self.tab_checks)
        form.pack(fill="x", padx=10, pady=8)

        ctk.CTkLabel(form, text="Session ID:").grid(row=0, column=0, padx=5, pady=5)
        self.sc_session_id = ctk.CTkEntry(form, width=90)
        self.sc_session_id.grid(row=0, column=1, padx=5, pady=5)

        ctk.CTkLabel(form, text="Camera:").grid(row=0, column=2, padx=5, pady=5)
        self.sc_cam = ctk.CTkOptionMenu(form, values=list(CAM_MIC_STATUSES))
        self.sc_cam.grid(row=0, column=3, padx=5, pady=5)

        ctk.CTkLabel(form, text="Mic:").grid(row=0, column=4, padx=5, pady=5)
        self.sc_mic = ctk.CTkOptionMenu(form, values=list(CAM_MIC_STATUSES))
        self.sc_mic.grid(row=0, column=5, padx=5, pady=5)

        ctk.CTkLabel(form, text="Browser:").grid(row=1, column=0, padx=5, pady=5)
        self.sc_browser = ctk.CTkOptionMenu(form, values=list(BROWSER_STATUSES))
        self.sc_browser.grid(row=1, column=1, padx=5, pady=5)

        ctk.CTkLabel(form, text="Network:").grid(row=1, column=2, padx=5, pady=5)
        self.sc_net = ctk.CTkOptionMenu(form, values=list(NETWORK_STATUSES))
        self.sc_net.grid(row=1, column=3, padx=5, pady=5)

        ctk.CTkLabel(form, text="Overall:").grid(row=1, column=4, padx=5, pady=5)
        self.sc_overall = ctk.CTkOptionMenu(form, values=list(OVERALL_RESULTS))
        self.sc_overall.grid(row=1, column=5, padx=5, pady=5)

        ctk.CTkButton(form, text="Log Check (INSERT)", command=self._insert_check).grid(
            row=0, column=6, padx=6, pady=5
        )

        del_frame = ctk.CTkFrame(self.tab_checks)
        del_frame.pack(fill="x", padx=10, pady=(0, 4))
        ctk.CTkLabel(del_frame, text="Delete Check ID:").pack(side="left", padx=6)
        self.sc_delete_id = ctk.CTkEntry(del_frame, width=90)
        self.sc_delete_id.pack(side="left", padx=6)
        ctk.CTkButton(
            del_frame,
            text="Delete Check (DELETE)",
            fg_color="#B23B3B",
            hover_color="#8E2D2D",
            command=self._delete_check,
        ).pack(side="left", padx=6)
        ctk.CTkButton(
            del_frame, text="Load Checks (JOIN)", command=self.load_checks
        ).pack(side="right", padx=6)

        self.checks_tree = self._build_tree(
            self.tab_checks,
            ("check_id", "session_id", "student_name", "check_time", "camera_status", "microphone_status", "browser_status", "network_status", "overall_result"),
            height=11,
        )

    def load_checks(self) -> None:
        cols, rows = self._fetch_rows(
            """
            SELECT
                sc.check_id,
                sc.session_id,
                s.name AS student_name,
                sc.check_time,
                sc.camera_status,
                sc.microphone_status,
                sc.browser_status,
                sc.network_status,
                sc.overall_result
            FROM dbo.SystemCheck AS sc
            INNER JOIN dbo.ExamSession AS es ON sc.session_id = es.session_id
            INNER JOIN dbo.Student AS s ON es.student_id = s.student_id
            ORDER BY sc.check_id DESC;
            """
        )
        self._populate_tree(self.checks_tree, cols, rows)

    def _insert_check(self) -> None:
        session_id = self._parse_positive_int(self.sc_session_id.get(), "Session ID")
        if session_id is None:
            return
        affected = self._execute_write(
            """
            INSERT INTO dbo.SystemCheck
                (session_id, camera_status, microphone_status, browser_status, network_status, overall_result)
            VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                session_id,
                self.sc_cam.get(),
                self.sc_mic.get(),
                self.sc_browser.get(),
                self.sc_net.get(),
                self.sc_overall.get(),
            ),
            f"SystemCheck logged for session {session_id}.",
        )
        if affected:
            self.load_checks()

    def _delete_check(self) -> None:
        cid = self._parse_positive_int(self.sc_delete_id.get(), "Check ID")
        if cid is None:
            return
        if not messagebox.askyesno(
            "Confirm Delete", f"Delete SystemCheck where check_id = {cid}?"
        ):
            return
        affected = self._execute_write(
            "DELETE FROM dbo.SystemCheck WHERE check_id = ?;",
            (cid,),
            f"Deleted SystemCheck {cid}.",
        )
        if affected == 0:
            messagebox.showinfo("Not Found", f"No SystemCheck found with check_id = {cid}.")
        if affected is not None:
            self.load_checks()

    # ------------------------------------------------------------------
    # Tab 4: Exam Monitoring Views & Member 2 Queries (Q01-Q03)
    # ------------------------------------------------------------------
    def _build_monitoring_tab(self) -> None:
        bar = ctk.CTkFrame(self.tab_monitoring)
        bar.pack(fill="x", padx=10, pady=8)

        buttons = [
            ("Identity Verifications", self._view_verifications),
            ("Disconnections (Derived Min)", self._view_disconnections),
            ("Recordings (URIs)", self._view_recordings),
            ("AI Events (Flags Only)", self._view_ai_events),
            ("Run Q01", self._run_q01),
            ("Run Q02", self._run_q02),
            ("Run Q03", self._run_q03),
        ]
        for text, cmd in buttons:
            ctk.CTkButton(bar, text=text, width=130, command=cmd).pack(
                side="left", padx=4, pady=6
            )

        note = ctk.CTkLabel(
            self.tab_monitoring,
            text="Governance Note: AI events are evidence flags for human review only — AI never stops exams or decides misconduct.",
            text_color="#9AA5B1",
        )
        note.pack(anchor="w", padx=12, pady=(0, 4))

        self.mon_tree = self._build_tree(self.tab_monitoring, ("Info",), height=13)

    def _load_monitoring_view(self, sql: str) -> None:
        cols, rows = self._fetch_rows(sql)
        self._populate_tree(self.mon_tree, cols, rows)

    def _view_verifications(self) -> None:
        self._load_monitoring_view(
            """
            SELECT
                iv.verification_id,
                iv.session_id,
                s.name AS student_name,
                iv.method,
                p.name AS proctor_name,
                iv.verification_time,
                iv.outcome,
                iv.failure_reason
            FROM dbo.IdentityVerification AS iv
            INNER JOIN dbo.ExamSession AS es ON iv.session_id = es.session_id
            INNER JOIN dbo.Student AS s ON es.student_id = s.student_id
            LEFT JOIN dbo.Proctor AS p ON iv.proctor_id = p.proctor_id
            ORDER BY iv.verification_id DESC;
            """
        )

    def _view_disconnections(self) -> None:
        self._load_monitoring_view(
            """
            SELECT
                d.disconnection_id,
                d.session_id,
                s.name AS student_name,
                d.disconnect_time,
                d.reconnect_time,
                DATEDIFF(MINUTE, d.disconnect_time, d.reconnect_time) AS derived_duration_minutes,
                i.name AS deciding_instructor
            FROM dbo.Disconnection AS d
            INNER JOIN dbo.ExamSession AS es ON d.session_id = es.session_id
            INNER JOIN dbo.Student AS s ON es.student_id = s.student_id
            LEFT JOIN dbo.Instructor AS i ON d.instructor_id = i.instructor_id
            ORDER BY d.disconnection_id DESC;
            """
        )

    def _view_recordings(self) -> None:
        self._load_monitoring_view(
            """
            SELECT
                r.recording_id,
                r.session_id,
                r.recording_type,
                r.file_reference,
                r.created_at,
                r.encryption_status,
                r.retention_status
            FROM dbo.Recording AS r
            ORDER BY r.recording_id DESC;
            """
        )

    def _view_ai_events(self) -> None:
        self._load_monitoring_view(
            """
            SELECT
                ae.event_id,
                ae.session_id,
                s.name AS student_name,
                ae.event_type,
                ae.event_time,
                ae.severity_score,
                r.file_reference AS evidence_uri
            FROM dbo.AIEvent AS ae
            INNER JOIN dbo.ExamSession AS es ON ae.session_id = es.session_id
            INNER JOIN dbo.Student AS s ON es.student_id = s.student_id
            INNER JOIN dbo.Recording AS r ON ae.recording_id = r.recording_id
            ORDER BY ae.severity_score DESC, ae.event_time DESC;
            """
        )

    def _run_q01(self) -> None:
        self._load_monitoring_view(
            """
            SELECT
                sc.overall_result AS OverallResult,
                COUNT(*) AS TotalChecks,
                COUNT(DISTINCT sc.session_id) AS DistinctSessionsChecked
            FROM dbo.SystemCheck AS sc
            GROUP BY sc.overall_result
            ORDER BY TotalChecks DESC, sc.overall_result ASC;
            """
        )

    def _run_q02(self) -> None:
        self._load_monitoring_view(
            """
            SELECT
                es.session_id AS SessionID,
                es.student_id AS StudentID,
                es.exam_id AS ExamID,
                es.start_time AS SessionStartTime,
                es.end_time AS SessionEndTime,
                es.identity_check_result AS IdentityCheckResult,
                COUNT(d.disconnection_id) AS DisconnectionCount,
                COALESCE(SUM(DATEDIFF(MINUTE, d.disconnect_time, d.reconnect_time)), 0) AS TotalReconnectMinutes
            FROM dbo.ExamSession AS es
            LEFT JOIN dbo.Disconnection AS d ON es.session_id = d.session_id
            GROUP BY
                es.session_id, es.student_id, es.exam_id,
                es.start_time, es.end_time, es.identity_check_result
            ORDER BY DisconnectionCount DESC, es.session_id ASC;
            """
        )

    def _run_q03(self) -> None:
        self._load_monitoring_view(
            """
            SELECT
                es.session_id AS SessionID,
                es.student_id AS StudentID,
                es.exam_id AS ExamID,
                DATEDIFF(MINUTE, es.start_time, es.end_time) AS SessionDurationMinutes,
                (
                    SELECT CAST(
                        AVG(CAST(DATEDIFF(MINUTE, sub.start_time, sub.end_time) AS DECIMAL(10, 2)))
                        AS DECIMAL(10, 2)
                    )
                    FROM dbo.ExamSession AS sub
                    WHERE sub.start_time IS NOT NULL AND sub.end_time IS NOT NULL
                ) AS OverallAvgDurationMinutes
            FROM dbo.ExamSession AS es
            WHERE es.start_time IS NOT NULL
              AND es.end_time IS NOT NULL
              AND CAST(DATEDIFF(MINUTE, es.start_time, es.end_time) AS DECIMAL(10, 2)) > (
                  SELECT AVG(CAST(DATEDIFF(MINUTE, sub.start_time, sub.end_time) AS DECIMAL(10, 2)))
                  FROM dbo.ExamSession AS sub
                  WHERE sub.start_time IS NOT NULL AND sub.end_time IS NOT NULL
              )
            ORDER BY SessionDurationMinutes DESC, es.session_id ASC;
            """
        )


ModuleFrame = MonitoringBookingFrame


def main() -> None:
    """Standalone launcher for Member 2 module verification."""
    ctk.set_appearance_mode("System")
    ctk.set_default_color_theme("blue")
    app = ctk.CTk()
    app.title("MERSAD — Member 2 Monitoring & Testing Center Module")
    app.geometry("1120x680")
    frame = MonitoringBookingFrame(app)
    frame.pack(fill="both", expand=True)
    app.mainloop()


if __name__ == "__main__":
    main()
