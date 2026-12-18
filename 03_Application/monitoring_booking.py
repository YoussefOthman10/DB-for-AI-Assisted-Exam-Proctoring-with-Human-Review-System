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

import ui_theme
from ui_theme import C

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
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(master, **kwargs)
        self.get_connection = get_connection or _default_get_connection

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.tabs = ui_theme.make_tabview(self)
        self.tabs.grid(row=0, column=0, sticky="nsew")

        self.tab_centers = self.tabs.add("Testing Centers")
        self.tab_bookings = self.tabs.add("Bookings")
        self.tab_checks = self.tabs.add("System Checks")
        self.tab_monitoring = self.tabs.add("Monitoring & Q01-Q03")

        self._build_centers_tab()
        self._build_bookings_tab()
        self._build_checks_tab()
        self._build_monitoring_tab()

        # Populate initial views so tabs open with live records
        self.load_centers()
        self.load_bookings_joined()
        self.load_checks()
        self._view_verifications()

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
            ui_theme.show_error(self, str(exc), title="Database Query Error")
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
            ui_theme.show_info(self, f"{success_msg} (Rows affected: {affected})", title="Success")
            return affected
        except (pyodbc.Error, _DbError) as exc:
            if conn is not None:
                try:
                    conn.rollback()
                except pyodbc.Error:
                    pass
            ui_theme.show_error(self, str(exc), title="Database Write Error")
            return None
        finally:
            if conn is not None:
                conn.close()

    @staticmethod
    def _build_tree(
        parent: Any, columns: Sequence[str], height: int = 10
    ) -> ttk.Treeview:
        container = ui_theme.card_frame(parent)
        container.pack(fill="both", expand=True, padx=10, pady=(4, 8))

        ui_theme.apply_ttk_theme()
        tree = ttk.Treeview(
            container,
            columns=columns,
            show="headings",
            height=height,
            style="Mersad.Treeview",
            selectmode="browse",
        )
        ui_theme.register_tree(tree)
        vsb = ttk.Scrollbar(
            container, orient="vertical", command=tree.yview, style="Mersad.Vertical.TScrollbar"
        )
        hsb = ttk.Scrollbar(
            container, orient="horizontal", command=tree.xview, style="Mersad.Horizontal.TScrollbar"
        )
        tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)

        for col in columns:
            tree.heading(col, text=col)
            tree.column(col, width=130, anchor="w")

        tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(8, 0))
        vsb.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=(8, 0))
        hsb.grid(row=1, column=0, sticky="ew", padx=(8, 0))
        footer = ctk.CTkFrame(container, fg_color="transparent")
        footer.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(4, 8))
        ui_theme.make_status_legend(footer).pack(side="right")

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
        for idx, row in enumerate(rows):
            cleaned = ["" if val is None else str(val) for val in row]
            tag = ui_theme.classify_row_tag(cleaned, idx)
            tree.insert("", "end", values=cleaned, tags=(tag,))

    def _parse_positive_int(self, raw: str, field_name: str) -> Optional[int]:
        text = raw.strip()
        if not text.isdigit() or int(text) <= 0:
            ui_theme.show_warning(
                self, f"{field_name} must be a positive integer.", title="Validation Error"
            )
            return None
        return int(text)

    # ------------------------------------------------------------------
    # Tab 1: Testing Centers (SELECT, INSERT, DELETE)
    # ------------------------------------------------------------------
    def _build_centers_tab(self) -> None:
        form = ui_theme.card_frame(self.tab_centers)
        form.pack(fill="x", padx=10, pady=(8, 6))

        ctk.CTkLabel(form, text="Center Name:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(
            row=0, column=0, padx=(12, 6), pady=8, sticky="w"
        )
        self.tc_name_entry = ui_theme.make_entry(form, width=220, placeholder_text="e.g. NIU Lab C")
        self.tc_name_entry.grid(row=0, column=1, padx=6, pady=8)

        ctk.CTkLabel(form, text="Location:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(
            row=0, column=2, padx=(12, 6), pady=8, sticky="w"
        )
        self.tc_loc_entry = ui_theme.make_entry(form, width=260, placeholder_text="Building / Room")
        self.tc_loc_entry.grid(row=0, column=3, padx=6, pady=8)

        ui_theme.make_button(form, "Add Center (INSERT)", self._insert_center, variant="primary").grid(
            row=0, column=4, padx=10, pady=8
        )

        ctk.CTkLabel(form, text="Delete Center ID:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(
            row=1, column=0, padx=(12, 6), pady=(0, 10), sticky="w"
        )
        self.tc_delete_id = ui_theme.make_entry(form, width=120, placeholder_text="center_id")
        self.tc_delete_id.grid(row=1, column=1, padx=6, pady=(0, 10), sticky="w")

        ui_theme.make_button(form, "Delete Center (DELETE)", self._delete_center, variant="danger").grid(
            row=1, column=2, padx=6, pady=(0, 10), sticky="w"
        )

        ui_theme.make_button(form, "Refresh List (SELECT)", self.load_centers, variant="secondary").grid(
            row=1, column=4, padx=10, pady=(0, 10)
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
            ui_theme.show_warning(self, "Center name and location are required.", title="Validation Error")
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
        if not ui_theme.ask_yes_no(
            self,
            f"Delete TestingCenter where center_id = {cid}?\n(Fails safely if bookings reference it.)",
            title="Confirm Delete",
        ):
            return
        affected = self._execute_write(
            "DELETE FROM dbo.TestingCenter WHERE center_id = ?;",
            (cid,),
            f"Deleted TestingCenter {cid}.",
        )
        if affected == 0:
            ui_theme.show_info(self, f"No TestingCenter found with center_id = {cid}.", title="Not Found")
        if affected is not None:
            self.load_centers()

    # ------------------------------------------------------------------
    # Tab 2: Testing Center Bookings (SELECT, JOIN, INSERT, DELETE)
    # ------------------------------------------------------------------
    def _build_bookings_tab(self) -> None:
        form = ui_theme.card_frame(self.tab_bookings)
        form.pack(fill="x", padx=10, pady=(8, 6))

        ctk.CTkLabel(form, text="Student ID:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(row=0, column=0, padx=(12, 5), pady=6)
        self.bk_student_id = ui_theme.make_entry(form, width=90)
        self.bk_student_id.grid(row=0, column=1, padx=5, pady=6)

        ctk.CTkLabel(form, text="Exam ID:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(row=0, column=2, padx=5, pady=6)
        self.bk_exam_id = ui_theme.make_entry(form, width=90)
        self.bk_exam_id.grid(row=0, column=3, padx=5, pady=6)

        ctk.CTkLabel(form, text="Center ID:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(row=0, column=4, padx=5, pady=6)
        self.bk_center_id = ui_theme.make_entry(form, width=90)
        self.bk_center_id.grid(row=0, column=5, padx=5, pady=6)

        ctk.CTkLabel(form, text="Seat #:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(row=0, column=6, padx=5, pady=6)
        self.bk_seat = ui_theme.make_entry(form, width=90, placeholder_text="A-05")
        self.bk_seat.grid(row=0, column=7, padx=(5, 12), pady=6)

        ctk.CTkLabel(form, text="Status:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(row=1, column=0, padx=(12, 5), pady=(2, 10))
        self.bk_status = ui_theme.make_option_menu(form, list(BOOKING_STATUSES))
        self.bk_status.set("Pending")
        self.bk_status.grid(row=1, column=1, columnspan=2, padx=5, pady=(2, 10), sticky="w")

        ui_theme.make_button(form, "Create Booking (INSERT)", self._insert_booking, variant="primary").grid(
            row=1, column=3, columnspan=2, padx=5, pady=(2, 10)
        )

        ctk.CTkLabel(form, text="Delete Booking ID:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(row=1, column=5, padx=5, pady=(2, 10))
        self.bk_delete_id = ui_theme.make_entry(form, width=90)
        self.bk_delete_id.grid(row=1, column=6, padx=5, pady=(2, 10))

        ui_theme.make_button(form, "Delete Booking (DELETE)", self._delete_booking, variant="danger").grid(
            row=1, column=7, padx=(5, 12), pady=(2, 10)
        )

        btns = ui_theme.card_frame(self.tab_bookings)
        btns.pack(fill="x", padx=10, pady=(0, 6))
        ui_theme.make_button(btns, "Raw Bookings (SELECT)", self.load_bookings_raw, variant="secondary").pack(
            side="left", padx=(10, 6), pady=8
        )
        ui_theme.make_button(btns, "Booking Details (5-Table JOIN)", self.load_bookings_joined, variant="accent").pack(
            side="left", padx=6, pady=8
        )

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
            ui_theme.show_warning(self, "Seat number is required.", title="Validation Error")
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
        if not ui_theme.ask_yes_no(
            self, f"Delete TestingCenterBooking where booking_id = {bid}?", title="Confirm Delete"
        ):
            return
        affected = self._execute_write(
            "DELETE FROM dbo.TestingCenterBooking WHERE booking_id = ?;",
            (bid,),
            f"Deleted TestingCenterBooking {bid}.",
        )
        if affected == 0:
            ui_theme.show_info(self, f"No booking found with booking_id = {bid}.", title="Not Found")
        if affected is not None:
            self.load_bookings_joined()

    # ------------------------------------------------------------------
    # Tab 3: System Checks (SELECT/JOIN, INSERT, DELETE)
    # ------------------------------------------------------------------
    def _build_checks_tab(self) -> None:
        form = ui_theme.card_frame(self.tab_checks)
        form.pack(fill="x", padx=10, pady=(8, 6))

        ctk.CTkLabel(form, text="Session ID:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(row=0, column=0, padx=(12, 5), pady=6)
        self.sc_session_id = ui_theme.make_entry(form, width=90)
        self.sc_session_id.grid(row=0, column=1, padx=5, pady=6)

        ctk.CTkLabel(form, text="Camera:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(row=0, column=2, padx=5, pady=6)
        self.sc_cam = ui_theme.make_option_menu(form, list(CAM_MIC_STATUSES))
        self.sc_cam.grid(row=0, column=3, padx=5, pady=6)

        ctk.CTkLabel(form, text="Mic:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(row=0, column=4, padx=5, pady=6)
        self.sc_mic = ui_theme.make_option_menu(form, list(CAM_MIC_STATUSES))
        self.sc_mic.grid(row=0, column=5, padx=5, pady=6)

        ctk.CTkLabel(form, text="Browser:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(row=1, column=0, padx=(12, 5), pady=(2, 10))
        self.sc_browser = ui_theme.make_option_menu(form, list(BROWSER_STATUSES))
        self.sc_browser.grid(row=1, column=1, padx=5, pady=(2, 10))

        ctk.CTkLabel(form, text="Network:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(row=1, column=2, padx=5, pady=(2, 10))
        self.sc_net = ui_theme.make_option_menu(form, list(NETWORK_STATUSES))
        self.sc_net.grid(row=1, column=3, padx=5, pady=(2, 10))

        ctk.CTkLabel(form, text="Overall:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).grid(row=1, column=4, padx=5, pady=(2, 10))
        self.sc_overall = ui_theme.make_option_menu(form, list(OVERALL_RESULTS))
        self.sc_overall.grid(row=1, column=5, padx=5, pady=(2, 10))

        ui_theme.make_button(form, "Log Check (INSERT)", self._insert_check, variant="primary").grid(
            row=0, column=6, padx=10, pady=6
        )

        del_frame = ui_theme.card_frame(self.tab_checks)
        del_frame.pack(fill="x", padx=10, pady=(0, 6))
        ctk.CTkLabel(del_frame, text="Delete Check ID:", font=ui_theme.font_body(), text_color=C.TEXT_SEC).pack(
            side="left", padx=(12, 6), pady=8
        )
        self.sc_delete_id = ui_theme.make_entry(del_frame, width=90)
        self.sc_delete_id.pack(side="left", padx=6, pady=8)
        ui_theme.make_button(del_frame, "Delete Check (DELETE)", self._delete_check, variant="danger").pack(
            side="left", padx=6, pady=8
        )
        ui_theme.make_button(del_frame, "Load Checks (JOIN)", self.load_checks, variant="accent").pack(
            side="right", padx=10, pady=8
        )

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
        if not ui_theme.ask_yes_no(
            self, f"Delete SystemCheck where check_id = {cid}?", title="Confirm Delete"
        ):
            return
        affected = self._execute_write(
            "DELETE FROM dbo.SystemCheck WHERE check_id = ?;",
            (cid,),
            f"Deleted SystemCheck {cid}.",
        )
        if affected == 0:
            ui_theme.show_info(self, f"No SystemCheck found with check_id = {cid}.", title="Not Found")
        if affected is not None:
            self.load_checks()

    # ------------------------------------------------------------------
    # Tab 4: Exam Monitoring Views & Member 2 Queries (Q01-Q03)
    # ------------------------------------------------------------------
    def _build_monitoring_tab(self) -> None:
        bar = ui_theme.card_frame(self.tab_monitoring)
        bar.pack(fill="x", padx=10, pady=(8, 6))

        row1 = ctk.CTkFrame(bar, fg_color="transparent")
        row1.pack(fill="x", padx=10, pady=(8, 4))
        ctk.CTkLabel(row1, text="Monitoring Views:", font=ui_theme.font_bold(), text_color=C.TEXT_SEC).pack(
            side="left", padx=(0, 8)
        )
        for text, cmd in [
            ("Identity Verifications", self._view_verifications),
            ("Disconnections (Derived Min)", self._view_disconnections),
            ("Recordings (URIs)", self._view_recordings),
            ("AI Events (Flags Only)", self._view_ai_events),
        ]:
            ui_theme.make_button(row1, text, cmd, variant="secondary", width=155, height=30).pack(
                side="left", padx=4
            )

        row2 = ctk.CTkFrame(bar, fg_color="transparent")
        row2.pack(fill="x", padx=10, pady=(2, 8))
        ctk.CTkLabel(row2, text="Mandatory SQL:", font=ui_theme.font_bold(), text_color=C.TEXT_SEC).pack(
            side="left", padx=(0, 8)
        )
        for text, cmd, variant in [
            ("Run Q01: Check Summary", self._run_q01, "primary"),
            ("Run Q02: Disconnections", self._run_q02, "primary"),
            ("Run Q03: Long Sessions", self._run_q03, "accent"),
        ]:
            ui_theme.make_button(row2, text, cmd, variant=variant, width=170, height=30).pack(
                side="left", padx=4
            )

        note = ctk.CTkLabel(
            self.tab_monitoring,
            text="Governance Note: AI events are evidence flags for human review only — AI never stops exams or decides misconduct.",
            font=ui_theme.font_small(),
            text_color=C.TEXT_MUTED,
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
    ui_theme.init_theme()
    app = ctk.CTk()
    app.configure(fg_color=C.APP_BG)
    app.title("MERSAD — Member 2 Monitoring & Testing Center Module")
    app.geometry("1180x720")
    frame = MonitoringBookingFrame(app)
    frame.pack(fill="both", expand=True, padx=14, pady=14)
    app.mainloop()


if __name__ == "__main__":
    main()
