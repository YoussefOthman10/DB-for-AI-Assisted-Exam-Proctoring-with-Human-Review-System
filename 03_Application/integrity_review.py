
import customtkinter as ctk
import pyodbc

import db_connection
from db_connection import DatabaseError
import ui_theme
from ui_theme import C
from student_exam_management import (
    DataTable,
    ValidationError,
    _form_title,
    _labeled_combo,
    _labeled_entry,
    _set_entry,
    ask_yes_no,
    id_from_choice,
    parse_datetime,
    required_text,
    show_error,
    show_info,
)

MODULE_TITLE = "Reviews & Integrity"


ACTION_TYPES = ["Warning", "Observation", "Escalation"]
REVIEW_DECISIONS = ["No Issue", "Minor Issue", "Suspected Misconduct"]
CASE_STATUSES = ["Open", "Awaiting Response", "Under Review", "Decided", "Closed"]
APPEAL_OUTCOMES = ["Pending", "Upheld", "Rejected"]
DECISION_OUTCOMES = [
    "No Violation",
    "Violation - Warning",
    "Violation - Grade Penalty",
    "Referred",
]
NOTIFICATION_CHANNELS = ["Email", "Portal", "SMS"]
DELIVERY_STATUSES = ["Sent", "Delivered", "Failed"]


def _select_rows(sql, params=()):
    """Run a SELECT using shared db_connection.get_connection()."""
    conn = db_connection.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        columns = [d[0] for d in cursor.description] if cursor.description else []
        rows = [tuple(r) for r in cursor.fetchall()]
        return columns, rows
    except pyodbc.Error as error:
        raise DatabaseError(db_connection.friendly_error(error)) from error
    finally:
        conn.close()


def _run_dml(sql, params=()):
    """Run INSERT / UPDATE / DELETE with commit and rollback via db_connection."""
    conn = db_connection.get_connection()
    try:
        cursor = conn.cursor()
        cursor.execute(sql, params)
        conn.commit()
        return cursor.rowcount
    except pyodbc.Error as error:
        conn.rollback()
        raise DatabaseError(db_connection.friendly_error(error)) from error
    finally:
        conn.close()


def _confirm_and_delete(parent, table_name, pk_col, record_id, label):
    """Delete one row by primary key after confirmation; returns True if deleted."""
    record_id = (record_id or "").strip()
    if not record_id:
        show_error(parent, f"Select a {label} in the table first.", "Nothing selected")
        return False
    if not ask_yes_no(parent, f"Delete {label} #{record_id}?", "Confirm Delete"):
        return False
    try:
        count = _run_dml(
            f"DELETE FROM {table_name} WHERE {pk_col} = ?", (int(record_id),)
        )
    except DatabaseError as error:
        show_error(parent, str(error), "Delete failed")
        return False
    if count == 0:
        show_error(parent, f"{label} #{record_id} no longer exists.", "Delete failed")
        return False
    show_info(parent, f"{label} #{record_id} deleted.")
    return True


def _load_combo_list(combo, sql, fmt_fn, include_all=None):
    _, rows = _select_rows(sql)
    values = [fmt_fn(r) for r in rows]
    if include_all is not None:
        combo.configure(values=[include_all] + values)
        if not combo.get():
            combo.set(include_all)
    else:
        combo.configure(values=values or [""])


def _set_combo_by_prefix(combo, prefix_id):
    target = f"{prefix_id} - "
    for val in combo.cget("values"):
        if str(val).startswith(target):
            combo.set(val)
            return
    combo.set(str(prefix_id))


class ProctorActionsTab(ctk.CTkFrame):
    ALL = "All types"

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        form = ui_theme.scrollable_card_frame(self, width=380)
        form.grid(row=0, column=0, sticky="nsw", padx=(0, 12), pady=4)
        form.grid_columnconfigure(1, weight=1)
        _form_title(form, "Proctor Action")
        self.id_entry = _labeled_entry(form, 1, "Action ID", placeholder="(Auto-generated)")
        self.id_entry.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.event_combo = _labeled_combo(form, 2, "AI Event *", [])
        self.proctor_combo = _labeled_combo(form, 3, "Proctor *", [])
        self.type_combo = _labeled_combo(form, 4, "Action type *", ACTION_TYPES)
        self.time_entry = _labeled_entry(form, 5, "Action time *", placeholder="2026-12-12 10:30")
        self.warning_entry = _labeled_entry(form, 6, "Warning text", placeholder="Optional note/warning")

        ui_theme.make_button(form, "Add Proctor Action", self.insert_action, variant="primary").grid(
            row=7, column=0, columnspan=2, sticky="ew", padx=12, pady=(14, 4))
        ui_theme.make_button(form, "Update Selected", self.update_action, variant="accent").grid(
            row=8, column=0, columnspan=2, sticky="ew", padx=12, pady=4)
        ui_theme.make_button(form, "Delete Selected", self.delete_action, variant="danger").grid(
            row=9, column=0, columnspan=2, sticky="ew", padx=12, pady=4)
        ui_theme.make_button(form, "Clear", self.clear, variant="secondary").grid(
            row=10, column=0, columnspan=2, sticky="ew", padx=12, pady=(4, 12))

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", pady=4)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        bar = ui_theme.card_frame(right)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(bar, text="Filter type:", font=ui_theme.font_bold(), text_color=C.TEXT_SEC).pack(
            side="left", padx=(12, 8), pady=10)
        self.filter_combo = ui_theme.make_combo(
            bar, [self.ALL] + ACTION_TYPES, width=180, command=lambda _v: self.refresh())
        self.filter_combo.set(self.ALL)
        self.filter_combo.pack(side="left", pady=10)
        self.table = DataTable(right, on_select=self.on_select)
        self.table.grid(row=1, column=0, sticky="nsew")
        self.load_choices()
        self.refresh()

    def load_choices(self):
        try:
            _load_combo_list(
                self.event_combo,
                """SELECT ev.event_id, ev.event_type, s.name
                   FROM AIEvent ev, ExamSession es, Student s
                   WHERE es.session_id = ev.session_id
                     AND s.student_id = es.student_id""",
                lambda r: f"{r[0]} - {r[1]} ({r[2]})",
            )
            _load_combo_list(
                self.proctor_combo,
                "SELECT proctor_id, name FROM Proctor",
                lambda r: f"{r[0]} - {r[1]}",
            )
        except DatabaseError as error:
            show_error(self, str(error), "Could not load monitoring lists")

    def refresh(self):
        selected_type = self.filter_combo.get()
        base_sql = """SELECT pa.action_id AS [Action ID], pa.event_id AS [Event ID],
                             ev.event_type AS [AI Event], s.name AS [Student],
                             pa.proctor_id AS [Proctor ID], p.name AS [Proctor],
                             pa.action_type AS [Action Type], pa.action_time AS [Action Time],
                             pa.warning_text AS [Warning Text]
                      FROM ProctorAction pa, AIEvent ev, Proctor p, ExamSession es, Student s
                      WHERE ev.event_id = pa.event_id
                        AND p.proctor_id = pa.proctor_id
                        AND es.session_id = ev.session_id
                        AND s.student_id = es.student_id"""
        try:
            if selected_type in ("", self.ALL):
                cols, rows = _select_rows(base_sql)
            else:
                cols, rows = _select_rows(
                    base_sql + " AND pa.action_type = ?", (selected_type,)
                )
            self.table.load(cols, rows)
        except DatabaseError as error:
            show_error(self, str(error), "Could not load proctor actions")

    def on_select(self, row):
        if not row:
            return
        _set_entry(self.id_entry, row["Action ID"])
        _set_combo_by_prefix(self.event_combo, row["Event ID"])
        _set_combo_by_prefix(self.proctor_combo, row["Proctor ID"])
        self.type_combo.set(row["Action Type"])
        _set_entry(self.time_entry, row["Action Time"])
        _set_entry(self.warning_entry, row["Warning Text"])

    def clear(self):
        for e in (self.id_entry, self.time_entry, self.warning_entry):
            _set_entry(e, "")
        for c in (self.event_combo, self.proctor_combo, self.type_combo):
            c.set("")
        self.table.tree.selection_remove(self.table.tree.selection())

    def _read_form(self):
        event_id = id_from_choice(self.event_combo.get(), "AI Event")
        proctor_id = id_from_choice(self.proctor_combo.get(), "Proctor")
        action_type = self.type_combo.get()
        if action_type not in ACTION_TYPES:
            raise ValidationError("Please choose an Action type.")
        action_time = parse_datetime(self.time_entry.get(), "Action time")
        warning_text = self.warning_entry.get().strip() or None
        if warning_text and len(warning_text) > 300:
            raise ValidationError("Warning text must be at most 300 characters.")
        return event_id, proctor_id, action_type, action_time, warning_text

    def insert_action(self):
        try:
            event_id, proctor_id, action_type, action_time, warning_text = self._read_form()
            _run_dml(
                """INSERT INTO ProctorAction (event_id, proctor_id, action_type, action_time, warning_text)
                   VALUES (?, ?, ?, ?, ?)""",
                (event_id, proctor_id, action_type, action_time, warning_text))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Insert failed")
        show_info(self, "Proctor action added.")
        self.clear()
        self.refresh()

    def update_action(self):
        action_id = self.id_entry.get().strip()
        if not action_id:
            return show_error(self, "Select a proctor action in the table first.", "Nothing selected")
        try:
            event_id, proctor_id, action_type, action_time, warning_text = self._read_form()
            count = _run_dml(
                """UPDATE ProctorAction
                   SET event_id = ?, proctor_id = ?, action_type = ?, action_time = ?, warning_text = ?
                   WHERE action_id = ?""",
                (event_id, proctor_id, action_type, action_time, warning_text, int(action_id)))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Update failed")
        if count == 0:
            show_error(self, f"Proctor action #{action_id} no longer exists.", "Update failed")
        else:
            show_info(self, f"Proctor action #{action_id} updated.")
        self.refresh()

    def delete_action(self):
        if _confirm_and_delete(self, "ProctorAction", "action_id", self.id_entry.get(), "Proctor Action"):
            self.clear()
            self.refresh()


class ReviewsTab(ctk.CTkFrame):
    ALL = "All decisions"

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        form = ui_theme.scrollable_card_frame(self, width=380)
        form.grid(row=0, column=0, sticky="nsw", padx=(0, 12), pady=4)
        form.grid_columnconfigure(1, weight=1)
        _form_title(form, "Human Review")
        self.id_entry = _labeled_entry(form, 1, "Review ID", placeholder="(Auto-generated)")
        self.id_entry.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.event_combo = _labeled_combo(form, 2, "AI Event *", [])
        self.reviewer_combo = _labeled_combo(form, 3, "Reviewer *", [])
        self.time_entry = _labeled_entry(form, 4, "Review time *", placeholder="2026-12-12 10:30")
        self.decision_combo = _labeled_combo(form, 5, "Decision *", REVIEW_DECISIONS)
        self.notes_entry = _labeled_entry(form, 6, "Review notes", placeholder="Human evaluation notes")
        ctk.CTkLabel(form, text="Each AI event may have at most one Review.",
                     font=ui_theme.font_small(), text_color=C.TEXT_MUTED).grid(
            row=7, column=0, columnspan=2, sticky="w", padx=12)

        ui_theme.make_button(form, "Add Review", self.insert_review, variant="primary").grid(
            row=8, column=0, columnspan=2, sticky="ew", padx=12, pady=(14, 4))
        ui_theme.make_button(form, "Update Selected", self.update_review, variant="accent").grid(
            row=9, column=0, columnspan=2, sticky="ew", padx=12, pady=4)
        ui_theme.make_button(form, "Delete Selected", self.delete_review, variant="danger").grid(
            row=10, column=0, columnspan=2, sticky="ew", padx=12, pady=4)
        ui_theme.make_button(form, "Clear", self.clear, variant="secondary").grid(
            row=11, column=0, columnspan=2, sticky="ew", padx=12, pady=(4, 12))

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", pady=4)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        bar = ui_theme.card_frame(right)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(bar, text="Filter decision:", font=ui_theme.font_bold(), text_color=C.TEXT_SEC).pack(
            side="left", padx=(12, 8), pady=10)
        self.filter_combo = ui_theme.make_combo(
            bar, [self.ALL] + REVIEW_DECISIONS, width=210, command=lambda _v: self.refresh())
        self.filter_combo.set(self.ALL)
        self.filter_combo.pack(side="left", pady=10)
        self.table = DataTable(right, on_select=self.on_select)
        self.table.grid(row=1, column=0, sticky="nsew")
        self.load_choices()
        self.refresh()

    def load_choices(self):
        try:
            _load_combo_list(
                self.event_combo,
                """SELECT ev.event_id, ev.event_type, s.name
                   FROM AIEvent ev, ExamSession es, Student s
                   WHERE es.session_id = ev.session_id
                     AND s.student_id = es.student_id""",
                lambda r: f"{r[0]} - {r[1]} ({r[2]})",
            )
            _load_combo_list(
                self.reviewer_combo,
                "SELECT reviewer_id, name FROM Reviewer",
                lambda r: f"{r[0]} - {r[1]}",
            )
        except DatabaseError as error:
            show_error(self, str(error), "Could not load reviewer lists")

    def refresh(self):
        choice = self.filter_combo.get()
        base_sql = """SELECT r.review_id AS [Review ID], r.event_id AS [Event ID],
                             ev.event_type AS [AI Event], s.name AS [Student],
                             r.reviewer_id AS [Reviewer ID], rv.name AS [Reviewer],
                             r.review_time AS [Review Time], r.decision AS [Decision],
                             r.review_notes AS [Review Notes]
                      FROM Review r, AIEvent ev, Reviewer rv, ExamSession es, Student s
                      WHERE ev.event_id = r.event_id
                        AND rv.reviewer_id = r.reviewer_id
                        AND es.session_id = ev.session_id
                        AND s.student_id = es.student_id"""
        try:
            if choice in ("", self.ALL):
                cols, rows = _select_rows(base_sql)
            else:
                cols, rows = _select_rows(
                    base_sql + " AND r.decision = ?", (choice,)
                )
            self.table.load(cols, rows)
        except DatabaseError as error:
            show_error(self, str(error), "Could not load reviews")

    def on_select(self, row):
        if not row:
            return
        _set_entry(self.id_entry, row["Review ID"])
        _set_combo_by_prefix(self.event_combo, row["Event ID"])
        _set_combo_by_prefix(self.reviewer_combo, row["Reviewer ID"])
        _set_entry(self.time_entry, row["Review Time"])
        self.decision_combo.set(row["Decision"])
        _set_entry(self.notes_entry, row["Review Notes"])

    def clear(self):
        for e in (self.id_entry, self.time_entry, self.notes_entry):
            _set_entry(e, "")
        for c in (self.event_combo, self.reviewer_combo, self.decision_combo):
            c.set("")
        self.table.tree.selection_remove(self.table.tree.selection())

    def _read_form(self):
        event_id = id_from_choice(self.event_combo.get(), "AI Event")
        reviewer_id = id_from_choice(self.reviewer_combo.get(), "Reviewer")
        review_time = parse_datetime(self.time_entry.get(), "Review time")
        decision = self.decision_combo.get()
        if decision not in REVIEW_DECISIONS:
            raise ValidationError("Please choose a Review decision.")
        notes = self.notes_entry.get().strip() or None
        if notes and len(notes) > 1000:
            raise ValidationError("Review notes must be at most 1000 characters.")
        return event_id, reviewer_id, review_time, decision, notes

    def insert_review(self):
        try:
            event_id, reviewer_id, review_time, decision, notes = self._read_form()
            _run_dml(
                """INSERT INTO Review (event_id, reviewer_id, review_time, decision, review_notes)
                   VALUES (?, ?, ?, ?, ?)""",
                (event_id, reviewer_id, review_time, decision, notes))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Insert failed")
        show_info(self, "Review added.")
        self.clear()
        self.refresh()

    def update_review(self):
        review_id = self.id_entry.get().strip()
        if not review_id:
            return show_error(self, "Select a review in the table first.", "Nothing selected")
        try:
            event_id, reviewer_id, review_time, decision, notes = self._read_form()
            count = _run_dml(
                """UPDATE Review
                   SET event_id = ?, reviewer_id = ?, review_time = ?, decision = ?, review_notes = ?
                   WHERE review_id = ?""",
                (event_id, reviewer_id, review_time, decision, notes, int(review_id)))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Update failed")
        if count == 0:
            show_error(self, f"Review #{review_id} no longer exists.", "Update failed")
        else:
            show_info(self, f"Review #{review_id} updated.")
        self.refresh()

    def delete_review(self):
        if _confirm_and_delete(self, "Review", "review_id", self.id_entry.get(), "Review"):
            self.clear()
            self.refresh()

class IntegrityCasesTab(ctk.CTkFrame):
    ALL = "All statuses"

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        form = ui_theme.scrollable_card_frame(self, width=380)
        form.grid(row=0, column=0, sticky="nsw", padx=(0, 12), pady=4)
        form.grid_columnconfigure(1, weight=1)
        _form_title(form, "Integrity Case")
        self.id_entry = _labeled_entry(form, 1, "Case ID", placeholder="(Auto-generated)")
        self.id_entry.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.student_combo = _labeled_combo(form, 2, "Student *", [])
        self.exam_combo = _labeled_combo(form, 3, "Exam *", [])
        self.review_combo = _labeled_combo(form, 4, "Review *", [])
        self.committee_combo = _labeled_combo(form, 5, "Committee *", [])
        self.status_combo = _labeled_combo(form, 6, "Case status *", CASE_STATUSES)
        self.status_combo.set("Open")
        self.opened_entry = _labeled_entry(form, 7, "Opened date *", placeholder="2026-12-12 11:30")
        self.due_entry = _labeled_entry(form, 8, "Response due *", placeholder="2026-12-19 23:59")
        self.deletion_entry = _labeled_entry(form, 9, "Rec. deletion date", placeholder="Optional YYYY-MM-DD HH:MM")
        ctk.CTkLabel(form, text="Rule BR-12: response due date >= opened date.",
                     font=ui_theme.font_small(), text_color=C.TEXT_MUTED).grid(
            row=10, column=0, columnspan=2, sticky="w", padx=12)

        ui_theme.make_button(form, "Open Integrity Case", self.insert_case, variant="primary").grid(
            row=11, column=0, columnspan=2, sticky="ew", padx=12, pady=(14, 4))
        ui_theme.make_button(form, "Update Selected", self.update_case, variant="accent").grid(
            row=12, column=0, columnspan=2, sticky="ew", padx=12, pady=4)
        ui_theme.make_button(form, "Clear", self.clear, variant="secondary").grid(
            row=13, column=0, columnspan=2, sticky="ew", padx=12, pady=(4, 12))

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", pady=4)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        bar = ui_theme.card_frame(right)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(bar, text="Filter:", font=ui_theme.font_bold(), text_color=C.TEXT_SEC).pack(
            side="left", padx=(12, 6), pady=10)
        self.filter_combo = ui_theme.make_combo(
            bar, [self.ALL] + CASE_STATUSES, width=145, command=lambda _v: self.refresh())
        self.filter_combo.set(self.ALL)
        self.filter_combo.pack(side="left", padx=(0, 10), pady=10)
        self.search_entry = ui_theme.make_entry(bar, width=155, placeholder_text="Search student...")
        self.search_entry.pack(side="left", pady=10)
        self.search_entry.bind("<Return>", lambda _e: self.refresh())
        ui_theme.make_button(bar, "Search", self.refresh, variant="primary", width=84, height=32).pack(
            side="left", padx=(8, 12), pady=10)
        self.table = DataTable(right, on_select=self.on_select)
        self.table.grid(row=1, column=0, sticky="nsew")
        self.load_choices()
        self.refresh()

    def load_choices(self):
        try:
            _load_combo_list(
                self.student_combo,
                "SELECT student_id, name FROM Student",
                lambda r: f"{r[0]} - {r[1]}",
            )
            _load_combo_list(
                self.exam_combo,
                "SELECT exam_id, course_id FROM Exam",
                lambda r: f"{r[0]} - {r[1]}",
            )
            _load_combo_list(
                self.review_combo,
                "SELECT review_id, decision FROM Review",
                lambda r: f"{r[0]} - {r[1]}",
            )
            _load_combo_list(
                self.committee_combo,
                "SELECT committee_id, name FROM AcademicIntegrityCommittee",
                lambda r: f"{r[0]} - {r[1]}",
            )
        except DatabaseError as error:
            show_error(self, str(error), "Could not load case lists")

    def refresh(self):
        choice = self.filter_combo.get()
        term = self.search_entry.get().strip()
        sql = """SELECT ic.case_id AS [Case ID],
                        ic.student_id AS [Student ID], s.name AS [Student],
                        ic.exam_id AS [Exam ID], e.course_id AS [Course],
                        ic.case_status AS [Case Status],
                        ic.opened_date AS [Opened Date],
                        ic.response_due_date AS [Response Due],
                        ic.recording_deletion_date AS [Rec. Deletion],
                        ic.review_id AS [Review ID], r.decision AS [Review Decision],
                        ic.committee_id AS [Committee ID], aic.name AS [Committee]
                 FROM IntegrityCase ic, Review r, AcademicIntegrityCommittee aic, Student s, Exam e
                 WHERE r.review_id = ic.review_id
                   AND aic.committee_id = ic.committee_id
                   AND s.student_id = ic.student_id
                   AND e.exam_id = ic.exam_id"""
        params = []
        if choice not in ("", self.ALL):
            sql += " AND ic.case_status = ?"
            params.append(choice)
        if term:
            sql += " AND s.name LIKE ?"
            params.append(f"%{term}%")
        try:
            self.table.load(*_select_rows(sql, tuple(params)))
        except DatabaseError as error:
            show_error(self, str(error), "Could not load integrity cases")

    def on_select(self, row):
        if not row:
            return
        _set_entry(self.id_entry, row["Case ID"])
        _set_combo_by_prefix(self.student_combo, row["Student ID"])
        _set_combo_by_prefix(self.exam_combo, row["Exam ID"])
        _set_combo_by_prefix(self.review_combo, row["Review ID"])
        _set_combo_by_prefix(self.committee_combo, row["Committee ID"])
        self.status_combo.set(row["Case Status"])
        _set_entry(self.opened_entry, row["Opened Date"])
        _set_entry(self.due_entry, row["Response Due"])
        _set_entry(self.deletion_entry, row["Rec. Deletion"])

    def clear(self):
        for e in (self.id_entry, self.opened_entry, self.due_entry, self.deletion_entry):
            _set_entry(e, "")
        for c in (self.student_combo, self.exam_combo, self.review_combo, self.committee_combo):
            c.set("")
        self.status_combo.set("Open")
        self.table.tree.selection_remove(self.table.tree.selection())

    def _read_form(self):
        student_id = id_from_choice(self.student_combo.get(), "Student")
        exam_id = id_from_choice(self.exam_combo.get(), "Exam")
        review_id = id_from_choice(self.review_combo.get(), "Review")
        committee_id = id_from_choice(self.committee_combo.get(), "Committee")
        status = self.status_combo.get()
        if status not in CASE_STATUSES:
            raise ValidationError("Please choose a valid Case status.")
        opened = parse_datetime(self.opened_entry.get(), "Opened date")
        due = parse_datetime(self.due_entry.get(), "Response due date")
        if due < opened:
            raise ValidationError("BR-12: response due date cannot precede opened date.")
        deletion = parse_datetime(self.deletion_entry.get(), "Recording deletion date", required=False)
        return student_id, exam_id, review_id, committee_id, status, opened, due, deletion

    def insert_case(self):
        try:
            student_id, exam_id, review_id, committee_id, status, opened, due, deletion = self._read_form()
            _run_dml(
                """INSERT INTO IntegrityCase
                       (student_id, exam_id, review_id, committee_id, case_status,
                        opened_date, response_due_date, recording_deletion_date)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (student_id, exam_id, review_id, committee_id, status, opened, due, deletion))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Insert failed")
        show_info(self, "Integrity case opened.")
        self.clear()
        self.refresh()

    def update_case(self):
        case_id = self.id_entry.get().strip()
        if not case_id:
            return show_error(self, "Select a case in the table first.", "Nothing selected")
        try:
            student_id, exam_id, review_id, committee_id, status, opened, due, deletion = self._read_form()
            count = _run_dml(
                """UPDATE IntegrityCase
                   SET student_id = ?, exam_id = ?, review_id = ?, committee_id = ?,
                       case_status = ?, opened_date = ?, response_due_date = ?, recording_deletion_date = ?
                   WHERE case_id = ?""",
                (student_id, exam_id, review_id, committee_id, status, opened, due, deletion, int(case_id)))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Update failed")
        if count == 0:
            show_error(self, f"Case #{case_id} no longer exists.", "Update failed")
        else:
            show_info(self, f"Case #{case_id} updated.")
        self.refresh()



class ResponsesAppealsTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

       
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        top.grid_columnconfigure(1, weight=1)
        top.grid_rowconfigure(0, weight=1)

        r_form = ui_theme.card_frame(top, width=380)
        r_form.grid(row=0, column=0, sticky="nsw", padx=(0, 12))
        r_form.grid_columnconfigure(1, weight=1)
        _form_title(r_form, "Student Response")
        self.resp_id = _labeled_entry(r_form, 1, "Response ID", placeholder="(Auto-generated)")
        self.resp_id.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.resp_case = _labeled_combo(r_form, 2, "Case *", [])
        self.resp_text = _labeled_entry(r_form, 3, "Response text *")
        self.resp_time = _labeled_entry(r_form, 4, "Submitted at *", placeholder="2026-12-12 15:00")
        btns1 = ctk.CTkFrame(r_form, fg_color="transparent")
        btns1.grid(row=5, column=0, columnspan=2, sticky="ew", padx=12, pady=10)
        ui_theme.make_button(btns1, "Add", self.add_response, variant="primary", width=78, height=32).pack(side="left", padx=2)
        ui_theme.make_button(btns1, "Update", self.update_response, variant="accent", width=78, height=32).pack(side="left", padx=2)
        ui_theme.make_button(btns1, "Delete", self.delete_response, variant="danger", width=78, height=32).pack(side="left", padx=2)
        ui_theme.make_button(btns1, "Clear", self.clear_response, variant="secondary", width=72, height=32).pack(side="left", padx=2)

        self.resp_table = DataTable(top, on_select=self.on_select_response, height=6)
        self.resp_table.grid(row=0, column=1, sticky="nsew")

        
        bot = ctk.CTkFrame(self, fg_color="transparent")
        bot.grid(row=1, column=0, sticky="nsew")
        bot.grid_columnconfigure(1, weight=1)
        bot.grid_rowconfigure(0, weight=1)

        a_form = ui_theme.card_frame(bot, width=380)
        a_form.grid(row=0, column=0, sticky="nsw", padx=(0, 12))
        a_form.grid_columnconfigure(1, weight=1)
        _form_title(a_form, "Appeal")
        self.app_id = _labeled_entry(a_form, 1, "Appeal ID", placeholder="(Auto-generated)")
        self.app_id.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.app_case = _labeled_combo(a_form, 2, "Case *", [])
        self.app_date = _labeled_entry(a_form, 3, "Appeal date *", placeholder="2026-12-12 16:00")
        self.app_reason = _labeled_entry(a_form, 4, "Reason *")
        self.app_outcome = _labeled_combo(a_form, 5, "Outcome *", APPEAL_OUTCOMES)
        self.app_outcome.set("Pending")
        btns2 = ctk.CTkFrame(a_form, fg_color="transparent")
        btns2.grid(row=6, column=0, columnspan=2, sticky="ew", padx=12, pady=10)
        ui_theme.make_button(btns2, "Add", self.add_appeal, variant="primary", width=78, height=32).pack(side="left", padx=2)
        ui_theme.make_button(btns2, "Update", self.update_appeal, variant="accent", width=78, height=32).pack(side="left", padx=2)
        ui_theme.make_button(btns2, "Delete", self.delete_appeal, variant="danger", width=78, height=32).pack(side="left", padx=2)
        ui_theme.make_button(btns2, "Clear", self.clear_appeal, variant="secondary", width=72, height=32).pack(side="left", padx=2)

        self.app_table = DataTable(bot, on_select=self.on_select_appeal, height=6)
        self.app_table.grid(row=0, column=1, sticky="nsew")

        self.load_choices()
        self.refresh()

    def load_choices(self):
        try:
            _, rows = _select_rows(
                """SELECT ic.case_id, s.name, e.course_id
                   FROM IntegrityCase ic, Student s, Exam e
                   WHERE s.student_id = ic.student_id
                     AND e.exam_id = ic.exam_id""")
        except DatabaseError as error:
            return show_error(self, str(error), "Could not load cases")
        values = [f"{cid} - {name} ({course})" for cid, name, course in rows] or [""]
        self.resp_case.configure(values=values)
        self.app_case.configure(values=values)

    def refresh(self):
        try:
            self.resp_table.load(*_select_rows(
                """SELECT sr.response_id AS [Response ID], sr.case_id AS [Case ID],
                          s.name AS [Student], sr.submitted_at AS [Submitted At],
                          sr.response_text AS [Response Text]
                   FROM StudentResponse sr, IntegrityCase ic, Student s
                   WHERE ic.case_id = sr.case_id
                     AND s.student_id = ic.student_id"""))
            self.app_table.load(*_select_rows(
                """SELECT ap.appeal_id AS [Appeal ID], ap.case_id AS [Case ID],
                          s.name AS [Student], ap.appeal_date AS [Appeal Date],
                          ap.appeal_outcome AS [Outcome], ap.appeal_reason AS [Reason]
                   FROM Appeal ap, IntegrityCase ic, Student s
                   WHERE ic.case_id = ap.case_id
                     AND s.student_id = ic.student_id"""))
        except DatabaseError as error:
            show_error(self, str(error), "Could not load responses/appeals")

    def on_select_response(self, row):
        if not row:
            return
        _set_entry(self.resp_id, row["Response ID"])
        _set_combo_by_prefix(self.resp_case, row["Case ID"])
        _set_entry(self.resp_text, row["Response Text"])
        _set_entry(self.resp_time, row["Submitted At"])

    def clear_response(self):
        for e in (self.resp_id, self.resp_text, self.resp_time):
            _set_entry(e, "")
        self.resp_case.set("")

    def add_response(self):
        try:
            case_id = id_from_choice(self.resp_case.get(), "Case")
            text = required_text(self.resp_text.get(), "Response text", 4000)
            submitted = parse_datetime(self.resp_time.get(), "Submitted at")
            _run_dml(
                "INSERT INTO StudentResponse (case_id, response_text, submitted_at) VALUES (?, ?, ?)",
                (case_id, text, submitted))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Insert failed")
        show_info(self, "Student response added.")
        self.clear_response()
        self.refresh()

    def update_response(self):
        rid = self.resp_id.get().strip()
        if not rid:
            return show_error(self, "Select a response first.", "Nothing selected")
        try:
            case_id = id_from_choice(self.resp_case.get(), "Case")
            text = required_text(self.resp_text.get(), "Response text", 4000)
            submitted = parse_datetime(self.resp_time.get(), "Submitted at")
            count = _run_dml(
                "UPDATE StudentResponse SET case_id = ?, response_text = ?, submitted_at = ? WHERE response_id = ?",
                (case_id, text, submitted, int(rid)))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Update failed")
        if count == 0:
            show_error(self, f"Response #{rid} no longer exists.", "Update failed")
        else:
            show_info(self, f"Response #{rid} updated.")
        self.refresh()

    def delete_response(self):
        if _confirm_and_delete(self, "StudentResponse", "response_id", self.resp_id.get(), "Student Response"):
            self.clear_response()
            self.refresh()

    def on_select_appeal(self, row):
        if not row:
            return
        _set_entry(self.app_id, row["Appeal ID"])
        _set_combo_by_prefix(self.app_case, row["Case ID"])
        _set_entry(self.app_date, row["Appeal Date"])
        _set_entry(self.app_reason, row["Reason"])
        self.app_outcome.set(row["Outcome"])

    def clear_appeal(self):
        for e in (self.app_id, self.app_date, self.app_reason):
            _set_entry(e, "")
        self.app_case.set("")
        self.app_outcome.set("Pending")

    def _read_appeal(self):
        case_id = id_from_choice(self.app_case.get(), "Case")
        appeal_date = parse_datetime(self.app_date.get(), "Appeal date")
        reason = required_text(self.app_reason.get(), "Appeal reason", 1000)
        outcome = self.app_outcome.get()
        if outcome not in APPEAL_OUTCOMES:
            raise ValidationError("Please choose a valid appeal outcome.")
        return case_id, appeal_date, reason, outcome

    def add_appeal(self):
        try:
            case_id, appeal_date, reason, outcome = self._read_appeal()
            _run_dml(
                "INSERT INTO Appeal (case_id, appeal_date, appeal_reason, appeal_outcome) VALUES (?, ?, ?, ?)",
                (case_id, appeal_date, reason, outcome))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Insert failed")
        show_info(self, "Appeal added.")
        self.clear_appeal()
        self.refresh()

    def update_appeal(self):
        aid = self.app_id.get().strip()
        if not aid:
            return show_error(self, "Select an appeal first.", "Nothing selected")
        try:
            case_id, appeal_date, reason, outcome = self._read_appeal()
            count = _run_dml(
                """UPDATE Appeal SET case_id = ?, appeal_date = ?, appeal_reason = ?, appeal_outcome = ?
                   WHERE appeal_id = ?""",
                (case_id, appeal_date, reason, outcome, int(aid)))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Update failed")
        if count == 0:
            show_error(self, f"Appeal #{aid} no longer exists.", "Update failed")
        else:
            show_info(self, f"Appeal #{aid} updated.")
        self.refresh()

    def delete_appeal(self):
        if _confirm_and_delete(self, "Appeal", "appeal_id", self.app_id.get(), "Appeal"):
            self.clear_appeal()
            self.refresh()


class DecisionsNoticesTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        top.grid_columnconfigure(1, weight=1)
        top.grid_rowconfigure(0, weight=1)

        d_form = ui_theme.card_frame(top, width=380)
        d_form.grid(row=0, column=0, sticky="nsw", padx=(0, 12))
        d_form.grid_columnconfigure(1, weight=1)
        _form_title(d_form, "Committee Decision")
        self.dec_id = _labeled_entry(d_form, 1, "Decision ID", placeholder="(Auto-generated)")
        self.dec_id.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.dec_case = _labeled_combo(d_form, 2, "Case *", [])
        self.dec_date = _labeled_entry(d_form, 3, "Decision date *", placeholder="2026-12-15 14:00")
        self.dec_outcome = _labeled_combo(d_form, 4, "Outcome *", DECISION_OUTCOMES)
        btns1 = ctk.CTkFrame(d_form, fg_color="transparent")
        btns1.grid(row=5, column=0, columnspan=2, sticky="ew", padx=12, pady=10)
        ui_theme.make_button(btns1, "Add", self.add_decision, variant="primary", width=78, height=32).pack(side="left", padx=2)
        ui_theme.make_button(btns1, "Update", self.update_decision, variant="accent", width=78, height=32).pack(side="left", padx=2)
        ui_theme.make_button(btns1, "Delete", self.delete_decision, variant="danger", width=78, height=32).pack(side="left", padx=2)
        ui_theme.make_button(btns1, "Clear", self.clear_decision, variant="secondary", width=72, height=32).pack(side="left", padx=2)

        self.dec_table = DataTable(top, on_select=self.on_select_decision, height=6)
        self.dec_table.grid(row=0, column=1, sticky="nsew")

        bot = ctk.CTkFrame(self, fg_color="transparent")
        bot.grid(row=1, column=0, sticky="nsew")
        bot.grid_columnconfigure(1, weight=1)
        bot.grid_rowconfigure(0, weight=1)

        n_form = ui_theme.card_frame(bot, width=380)
        n_form.grid(row=0, column=0, sticky="nsw", padx=(0, 12))
        n_form.grid_columnconfigure(1, weight=1)
        _form_title(n_form, "Case Notification")
        self.not_id = _labeled_entry(n_form, 1, "Notification ID", placeholder="(Auto-generated)")
        self.not_id.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.not_case = _labeled_combo(n_form, 2, "Case *", [])
        self.not_channel = _labeled_combo(n_form, 3, "Channel *", NOTIFICATION_CHANNELS)
        self.not_sent = _labeled_entry(n_form, 4, "Sent at *", placeholder="2026-12-15 14:05")
        self.not_status = _labeled_combo(n_form, 5, "Delivery *", DELIVERY_STATUSES)
        btns2 = ctk.CTkFrame(n_form, fg_color="transparent")
        btns2.grid(row=6, column=0, columnspan=2, sticky="ew", padx=12, pady=10)
        ui_theme.make_button(btns2, "Add", self.add_notice, variant="primary", width=78, height=32).pack(side="left", padx=2)
        ui_theme.make_button(btns2, "Update", self.update_notice, variant="accent", width=78, height=32).pack(side="left", padx=2)
        ui_theme.make_button(btns2, "Delete", self.delete_notice, variant="danger", width=78, height=32).pack(side="left", padx=2)
        ui_theme.make_button(btns2, "Clear", self.clear_notice, variant="secondary", width=72, height=32).pack(side="left", padx=2)

        self.not_table = DataTable(bot, on_select=self.on_select_notice, height=6)
        self.not_table.grid(row=0, column=1, sticky="nsew")

        self.load_choices()
        self.refresh()

    def load_choices(self):
        try:
            _, rows = _select_rows(
                """SELECT ic.case_id, s.name, e.course_id
                   FROM IntegrityCase ic, Student s, Exam e
                   WHERE s.student_id = ic.student_id
                     AND e.exam_id = ic.exam_id""")
        except DatabaseError as error:
            return show_error(self, str(error), "Could not load cases")
        values = [f"{cid} - {name} ({course})" for cid, name, course in rows] or [""]
        self.dec_case.configure(values=values)
        self.not_case.configure(values=values)

    def refresh(self):
        try:
            self.dec_table.load(*_select_rows(
                """SELECT cd.decision_id AS [Decision ID], cd.case_id AS [Case ID],
                          s.name AS [Student], aic.name AS [Committee],
                          cd.decision_date AS [Decision Date], cd.decision_outcome AS [Outcome]
                   FROM CommitteeDecision cd, IntegrityCase ic, Student s, AcademicIntegrityCommittee aic
                   WHERE ic.case_id = cd.case_id
                     AND s.student_id = ic.student_id
                     AND aic.committee_id = ic.committee_id"""))
            self.not_table.load(*_select_rows(
                """SELECT cn.notification_id AS [Notification ID], cn.case_id AS [Case ID],
                          s.name AS [Student], cn.channel AS [Channel],
                          cn.sent_at AS [Sent At], cn.delivery_status AS [Delivery Status]
                   FROM CaseNotification cn, IntegrityCase ic, Student s
                   WHERE ic.case_id = cn.case_id
                     AND s.student_id = ic.student_id"""))
        except DatabaseError as error:
            show_error(self, str(error), "Could not load decisions/notifications")

    def on_select_decision(self, row):
        if not row:
            return
        _set_entry(self.dec_id, row["Decision ID"])
        _set_combo_by_prefix(self.dec_case, row["Case ID"])
        _set_entry(self.dec_date, row["Decision Date"])
        self.dec_outcome.set(row["Outcome"])

    def clear_decision(self):
        for e in (self.dec_id, self.dec_date):
            _set_entry(e, "")
        for c in (self.dec_case, self.dec_outcome):
            c.set("")

    def add_decision(self):
        try:
            case_id = id_from_choice(self.dec_case.get(), "Case")
            dec_date = parse_datetime(self.dec_date.get(), "Decision date")
            outcome = self.dec_outcome.get()
            if outcome not in DECISION_OUTCOMES:
                raise ValidationError("Please choose a Decision outcome.")
            _run_dml(
                "INSERT INTO CommitteeDecision (case_id, decision_date, decision_outcome) VALUES (?, ?, ?)",
                (case_id, dec_date, outcome))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Insert failed")
        show_info(self, "Decision recorded.")
        self.clear_decision()
        self.refresh()

    def update_decision(self):
        did = self.dec_id.get().strip()
        if not did:
            return show_error(self, "Select a decision first.", "Nothing selected")
        try:
            case_id = id_from_choice(self.dec_case.get(), "Case")
            dec_date = parse_datetime(self.dec_date.get(), "Decision date")
            outcome = self.dec_outcome.get()
            if outcome not in DECISION_OUTCOMES:
                raise ValidationError("Please choose a Decision outcome.")
            count = _run_dml(
                """UPDATE CommitteeDecision SET case_id = ?, decision_date = ?, decision_outcome = ?
                   WHERE decision_id = ?""",
                (case_id, dec_date, outcome, int(did)))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Update failed")
        if count == 0:
            show_error(self, f"Decision #{did} no longer exists.", "Update failed")
        else:
            show_info(self, f"Decision #{did} updated.")
        self.refresh()

    def delete_decision(self):
        if _confirm_and_delete(self, "CommitteeDecision", "decision_id", self.dec_id.get(), "Committee Decision"):
            self.clear_decision()
            self.refresh()

    def on_select_notice(self, row):
        if not row:
            return
        _set_entry(self.not_id, row["Notification ID"])
        _set_combo_by_prefix(self.not_case, row["Case ID"])
        self.not_channel.set(row["Channel"])
        _set_entry(self.not_sent, row["Sent At"])
        self.not_status.set(row["Delivery Status"])

    def clear_notice(self):
        for e in (self.not_id, self.not_sent):
            _set_entry(e, "")
        for c in (self.not_case, self.not_channel, self.not_status):
            c.set("")

    def _read_notice(self):
        case_id = id_from_choice(self.not_case.get(), "Case")
        channel = self.not_channel.get()
        if channel not in NOTIFICATION_CHANNELS:
            raise ValidationError("Please choose a notification channel.")
        sent_at = parse_datetime(self.not_sent.get(), "Sent at")
        status = self.not_status.get()
        if status not in DELIVERY_STATUSES:
            raise ValidationError("Please choose a delivery status.")
        return case_id, channel, sent_at, status

    def add_notice(self):
        try:
            case_id, channel, sent_at, status = self._read_notice()
            _run_dml(
                "INSERT INTO CaseNotification (case_id, channel, sent_at, delivery_status) VALUES (?, ?, ?, ?)",
                (case_id, channel, sent_at, status))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Insert failed")
        show_info(self, "Notification added.")
        self.clear_notice()
        self.refresh()

    def update_notice(self):
        nid = self.not_id.get().strip()
        if not nid:
            return show_error(self, "Select a notification first.", "Nothing selected")
        try:
            case_id, channel, sent_at, status = self._read_notice()
            count = _run_dml(
                """UPDATE CaseNotification SET case_id = ?, channel = ?, sent_at = ?, delivery_status = ?
                   WHERE notification_id = ?""",
                (case_id, channel, sent_at, status, int(nid)))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as error:
            return show_error(self, str(error), "Update failed")
        if count == 0:
            show_error(self, f"Notification #{nid} no longer exists.", "Update failed")
        else:
            show_info(self, f"Notification #{nid} updated.")
        self.refresh()

    def delete_notice(self):
        if _confirm_and_delete(self, "CaseNotification", "notification_id", self.not_id.get(), "Notification"):
            self.clear_notice()
            self.refresh()

class ReviewersCommitteesTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(1, weight=1)

        # ---- Left: Reviewer ------------------------------------------------
        rev_bar = ui_theme.card_frame(self)
        rev_bar.grid(row=0, column=0, sticky="ew", padx=(0, 10), pady=(4, 10))
        ctk.CTkLabel(rev_bar, text="Reviewer:", font=ui_theme.font_bold(), text_color=C.TEXT_SEC).pack(side="left", padx=10, pady=10)
        self.rev_id = ui_theme.make_entry(rev_bar, width=50, state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.rev_id.pack(side="left", padx=4, pady=10)
        self.rev_name = ui_theme.make_entry(rev_bar, width=180, placeholder_text="Reviewer name")
        self.rev_name.pack(side="left", padx=4, pady=10)
        ui_theme.make_button(rev_bar, "Add", self.add_reviewer, variant="primary", width=62, height=32).pack(side="left", padx=2, pady=10)
        ui_theme.make_button(rev_bar, "Update", self.update_reviewer, variant="accent", width=68, height=32).pack(side="left", padx=2, pady=10)
        ui_theme.make_button(rev_bar, "Delete", self.delete_reviewer, variant="danger", width=68, height=32).pack(side="left", padx=(2, 8), pady=10)

        self.rev_table = DataTable(self, on_select=self.on_select_rev)
        self.rev_table.grid(row=1, column=0, sticky="nsew", padx=(0, 10))

        com_bar = ui_theme.card_frame(self)
        com_bar.grid(row=0, column=1, sticky="ew", pady=(4, 10))
        ctk.CTkLabel(com_bar, text="Committee:", font=ui_theme.font_bold(), text_color=C.TEXT_SEC).pack(side="left", padx=10, pady=10)
        self.com_id = ui_theme.make_entry(com_bar, width=50, state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.com_id.pack(side="left", padx=4, pady=10)
        self.com_name = ui_theme.make_entry(com_bar, width=200, placeholder_text="Committee name")
        self.com_name.pack(side="left", padx=4, pady=10)
        ui_theme.make_button(com_bar, "Add", self.add_committee, variant="primary", width=62, height=32).pack(side="left", padx=2, pady=10)
        ui_theme.make_button(com_bar, "Update", self.update_committee, variant="accent", width=68, height=32).pack(side="left", padx=2, pady=10)
        ui_theme.make_button(com_bar, "Delete", self.delete_committee, variant="danger", width=68, height=32).pack(side="left", padx=(2, 8), pady=10)

        self.com_table = DataTable(self, on_select=self.on_select_com)
        self.com_table.grid(row=1, column=1, sticky="nsew")
        self.refresh()

    def refresh(self):
        try:
            self.rev_table.load(*_select_rows(
                "SELECT reviewer_id AS [Reviewer ID], name AS [Reviewer Name] FROM Reviewer"))
            self.com_table.load(*_select_rows(
                "SELECT committee_id AS [Committee ID], name AS [Committee Name] FROM AcademicIntegrityCommittee"))
        except DatabaseError as error:
            show_error(self, str(error), "Could not load reviewers/committees")

    def on_select_rev(self, row):
        if row:
            _set_entry(self.rev_id, row["Reviewer ID"])
            _set_entry(self.rev_name, row["Reviewer Name"])

    def on_select_com(self, row):
        if row:
            _set_entry(self.com_id, row["Committee ID"])
            _set_entry(self.com_name, row["Committee Name"])

    def add_reviewer(self):
        try:
            name = required_text(self.rev_name.get(), "Reviewer name", 100)
            _run_dml("INSERT INTO Reviewer (name) VALUES (?)", (name,))
        except (ValidationError, DatabaseError) as error:
            return show_error(self, str(error), "Could not add reviewer")
        _set_entry(self.rev_id, "")
        _set_entry(self.rev_name, "")
        self.refresh()

    def update_reviewer(self):
        rid = self.rev_id.get().strip()
        if not rid:
            return show_error(self, "Select a reviewer first.", "Nothing selected")
        try:
            name = required_text(self.rev_name.get(), "Reviewer name", 100)
            _run_dml("UPDATE Reviewer SET name = ? WHERE reviewer_id = ?", (name, int(rid)))
        except (ValidationError, DatabaseError) as error:
            return show_error(self, str(error), "Could not update reviewer")
        self.refresh()

    def delete_reviewer(self):
        if _confirm_and_delete(self, "Reviewer", "reviewer_id", self.rev_id.get(), "Reviewer"):
            _set_entry(self.rev_id, "")
            _set_entry(self.rev_name, "")
            self.refresh()

    def add_committee(self):
        try:
            name = required_text(self.com_name.get(), "Committee name", 100)
            _run_dml("INSERT INTO AcademicIntegrityCommittee (name) VALUES (?)", (name,))
        except (ValidationError, DatabaseError) as error:
            return show_error(self, str(error), "Could not add committee")
        _set_entry(self.com_id, "")
        _set_entry(self.com_name, "")
        self.refresh()

    def update_committee(self):
        cid = self.com_id.get().strip()
        if not cid:
            return show_error(self, "Select a committee first.", "Nothing selected")
        try:
            name = required_text(self.com_name.get(), "Committee name", 100)
            _run_dml(
                "UPDATE AcademicIntegrityCommittee SET name = ? WHERE committee_id = ?", (name, int(cid)))
        except (ValidationError, DatabaseError) as error:
            return show_error(self, str(error), "Could not update committee")
        self.refresh()

    def delete_committee(self):
        if _confirm_and_delete(self, "AcademicIntegrityCommittee", "committee_id", self.com_id.get(), "Committee"):
            _set_entry(self.com_id, "")
            _set_entry(self.com_name, "")
            self.refresh()



class ModuleFrame(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        tabs = ui_theme.make_tabview(self)
        tabs.grid(row=0, column=0, sticky="nsew")
        builders = [
            ("Proctor Actions", ProctorActionsTab),
            ("Reviews", ReviewsTab),
            ("Integrity Cases", IntegrityCasesTab),
            ("Responses & Appeals", ResponsesAppealsTab),
            ("Decisions & Notices", DecisionsNoticesTab),
            ("Reviewers & Committees", ReviewersCommitteesTab),
        ]
        self.tabs = {}
        for name, cls in builders:
            page = tabs.add(name)
            page.grid_columnconfigure(0, weight=1)
            page.grid_rowconfigure(0, weight=1)
            self.tabs[name] = cls(page)
            self.tabs[name].grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        tabs.configure(command=lambda: self._on_tab(tabs.get()))

    def _on_tab(self, name):
        tab = self.tabs[name]
        if hasattr(tab, "load_choices"):
            tab.load_choices()
        tab.refresh()


if __name__ == "__main__":
    ui_theme.init_theme()
    app = ctk.CTk()
    app.configure(fg_color=C.APP_BG)
    app.title("MERSAD - " + MODULE_TITLE)
    app.geometry("1340x780")
    app.grid_columnconfigure(0, weight=1)
    app.grid_rowconfigure(0, weight=1)
    ModuleFrame(app).grid(row=0, column=0, sticky="nsew", padx=14, pady=14)
    app.mainloop()
