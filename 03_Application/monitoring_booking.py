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

All foreign-key and deletion selectors use live database-populated dropdowns
showing readable names alongside IDs so first-time users never need to guess IDs.
"""

from __future__ import annotations

import importlib
import os
import tkinter as tk
from tkinter import ttk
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


def _id_from_choice(choice: str, field_name: str) -> Optional[int]:
    text = (choice or "").strip()
    if " - " not in text:
        return None
    prefix = text.split(" - ", 1)[0].strip()
    if prefix.isdigit() and int(prefix) > 0:
        return int(prefix)
    return None


def _select_combo_by_id(combo: ctk.CTkComboBox, record_id: Any) -> None:
    prefix = f"{str(record_id).strip()} - "
    for val in combo.cget("values"):
        if str(val).startswith(prefix):
            combo.set(val)
            return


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

        self.tabs.configure(command=self._on_tab_changed)

        # Populate dropdowns and tables from live SQL Server on open
        self.refresh_all_choices()
        self.load_centers()
        self.load_bookings_joined()
        self.load_checks()
        self._view_verifications()

    def _on_tab_changed(self) -> None:
        tab = self.tabs.get()
        if tab == "Testing Centers":
            self._load_center_choices()
            self.load_centers()
        elif tab == "Bookings":
            self._load_booking_choices()
            self.load_bookings_joined()
        elif tab == "System Checks":
            self._load_check_choices()
            self.load_checks()

    def refresh_all_choices(self) -> None:
        self._load_center_choices()
        self._load_booking_choices()
        self._load_check_choices()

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
        parent: Any, columns: Sequence[str], height: int = 12, on_select: Optional[Callable[[dict[str, str]], None]] = None
    ) -> ttk.Treeview:
        container = ui_theme.card_frame(parent)
        container.pack(fill="both", expand=True, padx=8, pady=(4, 8))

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

        ui_theme.autofit_columns(tree, list(columns), [])

        tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(8, 0))
        vsb.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=(8, 0))
        hsb.grid(row=1, column=0, sticky="ew", padx=(8, 0))

        footer = ctk.CTkFrame(container, fg_color="transparent")
        footer.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(4, 8))
        count_lbl = ctk.CTkLabel(footer, text="", font=ui_theme.font_small(), text_color=C.TEXT_MUTED)
        count_lbl.pack(side="left")
        tree._count_label = count_lbl  # type: ignore[attr-defined]
        ui_theme.make_status_legend(footer).pack(side="right")

        container.grid_rowconfigure(0, weight=1)
        container.grid_columnconfigure(0, weight=1)

        if on_select:
            def _handle(_e: Any) -> None:
                sel = tree.selection()
                if not sel:
                    return
                cols = list(tree["columns"])
                vals = tree.item(sel[0], "values")
                on_select(dict(zip(cols, vals)))
            tree.bind("<<TreeviewSelect>>", _handle)

        return tree

    @staticmethod
    def _populate_tree(
        tree: ttk.Treeview,
        columns: Sequence[str],
        rows: Iterable[tuple[Any, ...]],
    ) -> None:
        row_list = list(rows)
        tree.delete(*tree.get_children())
        col_list = list(columns) if columns else list(tree["columns"])
        if col_list:
            tree["columns"] = col_list
            ui_theme.autofit_columns(tree, col_list, row_list)
        for idx, row in enumerate(row_list):
            cleaned = ["" if val is None else str(val) for v in row for val in (v,)]
            tag = ui_theme.classify_row_tag(cleaned, idx)
            tree.insert("", "end", values=cleaned, tags=(tag,))
        lbl = getattr(tree, "_count_label", None)
        if lbl is not None:
            lbl.configure(text=f"{len(row_list)} row(s)")

    @staticmethod
    def _labeled_widget(parent: Any, row: int, label: str, widget: Any) -> Any:
        ctk.CTkLabel(
            parent, text=label, anchor="w", font=ui_theme.font_body(), text_color=C.TEXT_SEC
        ).grid(row=row, column=0, sticky="w", padx=12, pady=5)
        widget.grid(row=row, column=1, sticky="ew", padx=12, pady=5)
        return widget

    @staticmethod
    def _set_combo_values(combo: ctk.CTkComboBox, values: list[str], placeholder: str) -> None:
        if values:
            combo.configure(values=values)
            if combo.get() not in values:
                combo.set(values[0])
        else:
            combo.configure(values=[placeholder])
            combo.set(placeholder)

    # ------------------------------------------------------------------
    # Tab 1: Testing Centers (SELECT, INSERT, DELETE)
    # ------------------------------------------------------------------
    def _build_centers_tab(self) -> None:
        self.tab_centers.grid_columnconfigure(1, weight=1)
        self.tab_centers.grid_rowconfigure(0, weight=1)

        form = ui_theme.scrollable_card_frame(self.tab_centers, width=370)
        form.grid(row=0, column=0, sticky="nsw", padx=(6, 12), pady=6)
        form.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(form, text="Testing Center", font=ui_theme.font_section(), text_color=C.TEXT).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(12, 8)
        )

        self.tc_id_entry = ui_theme.make_entry(form, width=220, placeholder_text="(Auto-generated)")
        self.tc_id_entry.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self._labeled_widget(form, 1, "Center ID", self.tc_id_entry)

        self.tc_name_entry = ui_theme.make_entry(form, width=220, placeholder_text="e.g. NIU Science Lab C")
        self._labeled_widget(form, 2, "Center Name *", self.tc_name_entry)

        self.tc_loc_entry = ui_theme.make_entry(form, width=220, placeholder_text="e.g. Building 4, Room 210")
        self._labeled_widget(form, 3, "Location *", self.tc_loc_entry)

        ctk.CTkLabel(
            form,
            text="* Required fields. Center ID is assigned automatically.",
            font=ui_theme.font_small(),
            text_color=C.TEXT_MUTED,
        ).grid(row=4, column=0, columnspan=2, sticky="w", padx=12, pady=(2, 8))

        ui_theme.make_button(form, "Add Center (INSERT)", self._insert_center, variant="primary").grid(
            row=5, column=0, columnspan=2, sticky="ew", padx=12, pady=(4, 6)
        )
        ui_theme.make_button(form, "Refresh List (SELECT)", self.load_centers, variant="secondary").grid(
            row=6, column=0, columnspan=2, sticky="ew", padx=12, pady=(0, 12)
        )

        # Divider + Delete section
        ctk.CTkFrame(form, height=1, fg_color=C.BORDER_CARD).grid(
            row=7, column=0, columnspan=2, sticky="ew", padx=12, pady=8
        )
        ctk.CTkLabel(form, text="Delete Testing Center", font=ui_theme.font_bold(), text_color=C.TEXT).grid(
            row=8, column=0, columnspan=2, sticky="w", padx=12, pady=(4, 4)
        )
        self.tc_delete_combo = ui_theme.make_combo(form, ["No centers available"], width=220)
        self._labeled_widget(form, 9, "Select Center *", self.tc_delete_combo)
        ctk.CTkLabel(
            form,
            text="Select a row in the table or choose from the dropdown.",
            font=ui_theme.font_small(),
            text_color=C.TEXT_MUTED,
        ).grid(row=10, column=0, columnspan=2, sticky="w", padx=12)
        ui_theme.make_button(form, "Delete Center (DELETE)", self._delete_center, variant="danger").grid(
            row=11, column=0, columnspan=2, sticky="ew", padx=12, pady=(10, 12)
        )

        right = ctk.CTkFrame(self.tab_centers, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", pady=2)
        self.centers_tree = self._build_tree(
            right,
            ("center_id", "name", "location"),
            height=14,
            on_select=self._on_select_center,
        )

    def _on_select_center(self, row: dict[str, str]) -> None:
        cid = row.get("center_id", "")
        if cid:
            _select_combo_by_id(self.tc_delete_combo, cid)

    def _load_center_choices(self) -> None:
        _, rows = self._fetch_rows(
            "SELECT center_id, name FROM dbo.TestingCenter ORDER BY center_id;"
        )
        vals = [f"{r[0]} - {r[1]}" for r in rows]
        self._set_combo_values(self.tc_delete_combo, vals, "No centers available")

    def load_centers(self) -> None:
        cols, rows = self._fetch_rows(
            "SELECT center_id, name, location FROM dbo.TestingCenter ORDER BY center_id;"
        )
        self._populate_tree(self.centers_tree, cols, rows)

    def _insert_center(self) -> None:
        name = self.tc_name_entry.get().strip()
        location = self.tc_loc_entry.get().strip()
        if not name or not location:
            ui_theme.show_warning(
                self, "Both Center Name and Location are required.", title="Validation Error"
            )
            return
        affected = self._execute_write(
            "INSERT INTO dbo.TestingCenter (name, location) VALUES (?, ?);",
            (name, location),
            f"Testing Center '{name}' created.",
        )
        if affected:
            self.tc_name_entry.delete(0, tk.END)
            self.tc_loc_entry.delete(0, tk.END)
            self.refresh_all_choices()
            self.load_centers()

    def _delete_center(self) -> None:
        cid = _id_from_choice(self.tc_delete_combo.get(), "Testing Center")
        if cid is None:
            ui_theme.show_warning(
                self, "Please select an existing Testing Center to delete.", title="Validation Error"
            )
            return
        if not ui_theme.ask_yes_no(
            self,
            f"Delete TestingCenter '{self.tc_delete_combo.get()}'?\n(Fails safely if bookings reference it.)",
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
            self.refresh_all_choices()
            self.load_centers()

    # ------------------------------------------------------------------
    # Tab 2: Testing Center Bookings (SELECT, JOIN, INSERT, DELETE)
    # ------------------------------------------------------------------
    def _build_bookings_tab(self) -> None:
        self.tab_bookings.grid_columnconfigure(1, weight=1)
        self.tab_bookings.grid_rowconfigure(0, weight=1)

        form = ui_theme.scrollable_card_frame(self.tab_bookings, width=390)
        form.grid(row=0, column=0, sticky="nsw", padx=(6, 12), pady=6)
        form.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(form, text="Create Booking", font=ui_theme.font_section(), text_color=C.TEXT).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(12, 8)
        )

        self.bk_id_entry = ui_theme.make_entry(form, width=220, placeholder_text="(Auto-generated)")
        self.bk_id_entry.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self._labeled_widget(form, 1, "Booking ID", self.bk_id_entry)

        self.bk_student_combo = ui_theme.make_combo(form, ["Loading students..."], width=220)
        self._labeled_widget(form, 2, "Student *", self.bk_student_combo)

        self.bk_exam_combo = ui_theme.make_combo(form, ["Loading exams..."], width=220)
        self._labeled_widget(form, 3, "Exam *", self.bk_exam_combo)

        self.bk_center_combo = ui_theme.make_combo(form, ["Loading centers..."], width=220)
        self._labeled_widget(form, 4, "Testing Center *", self.bk_center_combo)

        self.bk_seat = ui_theme.make_entry(form, width=220, placeholder_text="e.g. A-05 (Section-Seat)")
        self._labeled_widget(form, 5, "Seat Number *", self.bk_seat)

        self.bk_status = ui_theme.make_combo(form, list(BOOKING_STATUSES), width=220)
        self.bk_status.set("Pending")
        self._labeled_widget(form, 6, "Status *", self.bk_status)

        ctk.CTkLabel(
            form,
            text="Seat format: e.g. A-05 or B-12 (unique per center & exam).\nBooking time is recorded automatically by SQL Server.",
            font=ui_theme.font_small(),
            text_color=C.TEXT_MUTED,
            justify="left",
        ).grid(row=7, column=0, columnspan=2, sticky="w", padx=12, pady=(2, 8))

        ui_theme.make_button(form, "Create Booking (INSERT)", self._insert_booking, variant="primary").grid(
            row=8, column=0, columnspan=2, sticky="ew", padx=12, pady=(4, 12)
        )

        # Right side: view switcher + always-visible Delete bar + table
        right = ctk.CTkFrame(self.tab_bookings, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", pady=2)

        btns = ui_theme.card_frame(right)
        btns.pack(fill="x", padx=8, pady=(4, 6))
        ui_theme.make_button(btns, "Raw Bookings (SELECT)", self.load_bookings_raw, variant="secondary").pack(
            side="left", padx=(10, 6), pady=8
        )
        ui_theme.make_button(btns, "Booking Details (5-Table JOIN)", self.load_bookings_joined, variant="accent").pack(
            side="left", padx=6, pady=8
        )
        ui_theme.make_button(btns, "↻ Refresh Lists", self._load_booking_choices, variant="secondary", width=130).pack(
            side="right", padx=10, pady=8
        )

        del_bar = ui_theme.card_frame(right)
        del_bar.pack(fill="x", padx=8, pady=(0, 6))
        del_bar.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(del_bar, text="Delete Booking:", font=ui_theme.font_bold(), text_color=C.TEXT_SEC).grid(
            row=0, column=0, padx=(10, 6), pady=8, sticky="w"
        )
        self.bk_delete_combo = ui_theme.make_combo(
            del_bar, ["No bookings available"], width=180, command=self._on_delete_combo_changed
        )
        self.bk_delete_combo.grid(row=0, column=1, padx=4, pady=8, sticky="ew")
        self.bk_delete_id_display = ui_theme.make_entry(del_bar, width=56, placeholder_text="ID")
        self.bk_delete_id_display.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.bk_delete_id_display.grid(row=0, column=2, padx=6, pady=8)
        ui_theme.make_button(del_bar, "Delete Booking", self._delete_booking, variant="danger", width=130).grid(
            row=0, column=3, padx=(4, 10), pady=8
        )

        self.bookings_tree = self._build_tree(
            right,
            ("booking_id", "student_id", "exam_id", "center_id", "booking_time", "booking_status", "seat_number"),
            height=12,
            on_select=self._on_select_booking,
        )

    def _set_delete_id_display(self, bid: Any) -> None:
        self.bk_delete_id_display.configure(state="normal")
        self.bk_delete_id_display.delete(0, tk.END)
        if bid:
            self.bk_delete_id_display.insert(0, f"#{bid}")
        self.bk_delete_id_display.configure(state="disabled")

    def _on_delete_combo_changed(self, choice: str) -> None:
        bid = _id_from_choice(choice, "Booking")
        self._set_delete_id_display(bid)

    def _on_select_booking(self, row: dict[str, str]) -> None:
        bid = row.get("booking_id", "")
        if bid:
            _select_combo_by_id(self.bk_delete_combo, bid)
            self._set_delete_id_display(bid)

    def _load_booking_choices(self) -> None:
        _, students = self._fetch_rows("SELECT student_id, name FROM dbo.Student ORDER BY name;")
        self._set_combo_values(
            self.bk_student_combo,
            [f"{r[0]} - {r[1]}" for r in students],
            "No students found",
        )

        _, exams = self._fetch_rows(
            """
            SELECT e.exam_id, c.course_id, CONVERT(VARCHAR(16), e.exam_date, 120)
            FROM dbo.Exam AS e
            INNER JOIN dbo.Course AS c ON e.course_id = c.course_id
            ORDER BY e.exam_date;
            """
        )
        self._set_combo_values(
            self.bk_exam_combo,
            [f"{r[0]} - {r[1]} ({r[2]})" for r in exams],
            "No exams found",
        )

        _, centers = self._fetch_rows("SELECT center_id, name FROM dbo.TestingCenter ORDER BY name;")
        self._set_combo_values(
            self.bk_center_combo,
            [f"{r[0]} - {r[1]}" for r in centers],
            "No centers found",
        )

        _, bookings = self._fetch_rows(
            """
            SELECT b.booking_id, s.name, e.course_id, b.seat_number, b.booking_status
            FROM dbo.TestingCenterBooking AS b
            INNER JOIN dbo.Student AS s ON b.student_id = s.student_id
            INNER JOIN dbo.Exam AS e ON b.exam_id = e.exam_id
            ORDER BY b.booking_id DESC;
            """
        )
        self._set_combo_values(
            self.bk_delete_combo,
            [f"{r[0]} - {r[1]} - {r[2]} ({r[3]}, {r[4]})" for r in bookings],
            "No bookings available",
        )
        self._set_delete_id_display(_id_from_choice(self.bk_delete_combo.get(), "Booking"))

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
        sid = _id_from_choice(self.bk_student_combo.get(), "Student")
        eid = _id_from_choice(self.bk_exam_combo.get(), "Exam")
        cid = _id_from_choice(self.bk_center_combo.get(), "Testing Center")
        seat = self.bk_seat.get().strip()
        status = self.bk_status.get()

        if sid is None:
            ui_theme.show_warning(self, "Please select a valid Student from the dropdown.", title="Validation Error")
            return
        if eid is None:
            ui_theme.show_warning(self, "Please select a valid Exam from the dropdown.", title="Validation Error")
            return
        if cid is None:
            ui_theme.show_warning(self, "Please select a valid Testing Center from the dropdown.", title="Validation Error")
            return
        if not seat:
            ui_theme.show_warning(
                self, "Seat Number is required (for example: A-05).", title="Validation Error"
            )
            return
        if len(seat) > 10:
            ui_theme.show_warning(
                self, "Seat Number must be at most 10 characters (e.g. A-05).", title="Validation Error"
            )
            return
        if status not in BOOKING_STATUSES:
            ui_theme.show_warning(self, "Please select a valid Booking Status.", title="Validation Error")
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
            self._load_booking_choices()
            self.load_bookings_joined()

    def _delete_booking(self) -> None:
        bid = _id_from_choice(self.bk_delete_combo.get(), "Booking")
        if bid is None:
            ui_theme.show_warning(
                self, "Please select an existing booking to delete.", title="Validation Error"
            )
            return
        if not ui_theme.ask_yes_no(
            self,
            f"Delete TestingCenterBooking #{bid} ({self.bk_delete_combo.get()})?",
            title="Confirm Delete",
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
            self._load_booking_choices()
            self.load_bookings_joined()

    # ------------------------------------------------------------------
    # Tab 3: System Checks (SELECT/JOIN, INSERT, DELETE)
    # ------------------------------------------------------------------
    def _build_checks_tab(self) -> None:
        self.tab_checks.grid_columnconfigure(1, weight=1)
        self.tab_checks.grid_rowconfigure(0, weight=1)

        form = ui_theme.scrollable_card_frame(self.tab_checks, width=390)
        form.grid(row=0, column=0, sticky="nsw", padx=(6, 12), pady=6)
        form.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(form, text="Log System Check", font=ui_theme.font_section(), text_color=C.TEXT).grid(
            row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(12, 8)
        )

        self.sc_id_entry = ui_theme.make_entry(form, width=220, placeholder_text="(Auto-generated)")
        self.sc_id_entry.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self._labeled_widget(form, 1, "Check ID", self.sc_id_entry)

        self.sc_session_combo = ui_theme.make_combo(form, ["Loading sessions..."], width=220)
        self._labeled_widget(form, 2, "Exam Session *", self.sc_session_combo)

        self.sc_cam = ui_theme.make_combo(form, list(CAM_MIC_STATUSES), width=220)
        self.sc_cam.set("Pass")
        self._labeled_widget(form, 3, "Camera Status *", self.sc_cam)

        self.sc_mic = ui_theme.make_combo(form, list(CAM_MIC_STATUSES), width=220)
        self.sc_mic.set("Pass")
        self._labeled_widget(form, 4, "Microphone *", self.sc_mic)

        self.sc_browser = ui_theme.make_combo(form, list(BROWSER_STATUSES), width=220)
        self.sc_browser.set("Pass")
        self._labeled_widget(form, 5, "Browser Status *", self.sc_browser)

        self.sc_net = ui_theme.make_combo(form, list(NETWORK_STATUSES), width=220)
        self.sc_net.set("Pass")
        self._labeled_widget(form, 6, "Network Status *", self.sc_net)

        self.sc_overall = ui_theme.make_combo(form, list(OVERALL_RESULTS), width=220)
        self.sc_overall.set("Pass")
        self._labeled_widget(form, 7, "Overall Result *", self.sc_overall)

        ctk.CTkLabel(
            form,
            text="Check timestamp is recorded automatically (SYSDATETIME).",
            font=ui_theme.font_small(),
            text_color=C.TEXT_MUTED,
        ).grid(row=8, column=0, columnspan=2, sticky="w", padx=12, pady=(2, 8))

        ui_theme.make_button(form, "Log Check (INSERT)", self._insert_check, variant="primary").grid(
            row=9, column=0, columnspan=2, sticky="ew", padx=12, pady=(4, 12)
        )

        right = ctk.CTkFrame(self.tab_checks, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", pady=2)

        top_bar = ui_theme.card_frame(right)
        top_bar.pack(fill="x", padx=8, pady=(4, 6))
        ui_theme.make_button(top_bar, "Load Checks (JOIN)", self.load_checks, variant="accent").pack(
            side="left", padx=10, pady=8
        )
        ui_theme.make_button(top_bar, "↻ Refresh Lists", self._load_check_choices, variant="secondary", width=130).pack(
            side="right", padx=10, pady=8
        )

        sc_del_bar = ui_theme.card_frame(right)
        sc_del_bar.pack(fill="x", padx=8, pady=(0, 6))
        sc_del_bar.grid_columnconfigure(1, weight=1)
        ctk.CTkLabel(sc_del_bar, text="Delete Check:", font=ui_theme.font_bold(), text_color=C.TEXT_SEC).grid(
            row=0, column=0, padx=(10, 6), pady=8, sticky="w"
        )
        self.sc_delete_combo = ui_theme.make_combo(sc_del_bar, ["No checks available"], width=180)
        self.sc_delete_combo.grid(row=0, column=1, padx=4, pady=8, sticky="ew")
        ui_theme.make_button(sc_del_bar, "Delete Check", self._delete_check, variant="danger", width=130).grid(
            row=0, column=2, padx=(4, 10), pady=8
        )

        self.checks_tree = self._build_tree(
            right,
            ("check_id", "session_id", "student_name", "check_time", "camera_status", "microphone_status", "browser_status", "network_status", "overall_result"),
            height=12,
            on_select=self._on_select_check,
        )

    def _on_select_check(self, row: dict[str, str]) -> None:
        cid = row.get("check_id", "")
        if cid:
            _select_combo_by_id(self.sc_delete_combo, cid)

    def _load_check_choices(self) -> None:
        _, sessions = self._fetch_rows(
            """
            SELECT es.session_id, s.name, e.course_id
            FROM dbo.ExamSession AS es
            INNER JOIN dbo.Student AS s ON es.student_id = s.student_id
            INNER JOIN dbo.Exam AS e ON es.exam_id = e.exam_id
            ORDER BY es.session_id;
            """
        )
        self._set_combo_values(
            self.sc_session_combo,
            [f"{r[0]} - {r[1]} ({r[2]})" for r in sessions],
            "No sessions found",
        )

        _, checks = self._fetch_rows(
            """
            SELECT sc.check_id, sc.session_id, s.name, sc.overall_result
            FROM dbo.SystemCheck AS sc
            INNER JOIN dbo.ExamSession AS es ON sc.session_id = es.session_id
            INNER JOIN dbo.Student AS s ON es.student_id = s.student_id
            ORDER BY sc.check_id DESC;
            """
        )
        self._set_combo_values(
            self.sc_delete_combo,
            [f"{r[0]} - Session {r[1]} · {r[2]} ({r[3]})" for r in checks],
            "No checks available",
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
        session_id = _id_from_choice(self.sc_session_combo.get(), "Exam Session")
        if session_id is None:
            ui_theme.show_warning(
                self, "Please select a valid Exam Session from the dropdown.", title="Validation Error"
            )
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
            self._load_check_choices()
            self.load_checks()

    def _delete_check(self) -> None:
        cid = _id_from_choice(self.sc_delete_combo.get(), "System Check")
        if cid is None:
            ui_theme.show_warning(
                self, "Please select an existing System Check to delete.", title="Validation Error"
            )
            return
        if not ui_theme.ask_yes_no(
            self,
            f"Delete SystemCheck #{cid} ({self.sc_delete_combo.get()})?",
            title="Confirm Delete",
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
            self._load_check_choices()
            self.load_checks()

    # ------------------------------------------------------------------
    # Tab 4: Exam Monitoring Views & Member 2 Queries (Q01-Q03)
    # ------------------------------------------------------------------
    def _build_monitoring_tab(self) -> None:
        bar = ui_theme.card_frame(self.tab_monitoring)
        bar.pack(fill="x", padx=8, pady=(6, 6))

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
            ui_theme.make_button(row1, text, cmd, variant="secondary", width=165, height=30).pack(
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
            ui_theme.make_button(row2, text, cmd, variant=variant, width=180, height=30).pack(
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
                es.start_time AS SessionStartTime,
                es.end_time AS SessionEndTime,
                DATEDIFF(MINUTE, es.start_time, es.end_time) AS SessionDurationMinutes,
                (
                    SELECT AVG(DATEDIFF(MINUTE, sub.start_time, sub.end_time) * 1.0)
                    FROM dbo.ExamSession AS sub
                    WHERE sub.start_time IS NOT NULL AND sub.end_time IS NOT NULL
                ) AS OverallAvgDurationMinutes
            FROM dbo.ExamSession AS es
            WHERE es.start_time IS NOT NULL
              AND es.end_time IS NOT NULL
              AND DATEDIFF(MINUTE, es.start_time, es.end_time) * 1.0 > (
                  SELECT AVG(DATEDIFF(MINUTE, sub.start_time, sub.end_time) * 1.0)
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
    app.geometry("1220x740")
    frame = MonitoringBookingFrame(app)
    frame.pack(fill="both", expand=True, padx=14, pady=14)
    app.mainloop()


if __name__ == "__main__":
    main()
