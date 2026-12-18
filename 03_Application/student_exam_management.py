"""
MERSAD - AI-Assisted Exam Proctoring with Human Review
C-DE312 Team 22 - Member 1 GUI module: Student, Exam and Exam Session management

Database operations in this module (all parameterized, all through db_connection.py)
-------------------------------------------------------------------------------
INSERT  Student                        (Students tab  -> "Add Student")
INSERT  Exam + ExamAllowedMaterial     (Exams tab     -> "Add Exam", one transaction)
INSERT  ExamSession                    (Sessions tab  -> "Register for Exam")
UPDATE  Student      WHERE student_id = ?   (Students tab -> "Update Selected")
UPDATE  Exam         WHERE exam_id = ?      (Exams tab    -> "Update Selected", reschedule)
UPDATE  ExamSession  WHERE session_id = ?   (Sessions tab -> "Update Selected")
SELECT  Student (single table, with name search)
JOIN    Exam + Course + Instructor (+ ExamAllowedMaterial)      (Exams tab)
JOIN    ExamSession + Student + Exam + Course                   (Sessions tab)
JOIN    Instructor + Exam + Course  = Q07                       (Instructor Schedule tab)

Shared widgets (DataTable, show_error, show_info, ask_yes_no) live here and may be
imported by the other modules:  from student_exam_management import DataTable
"""

from datetime import datetime
from tkinter import ttk

import customtkinter as ctk

import db_connection
from db_connection import DatabaseError
import ui_theme
from ui_theme import C

MODULE_TITLE = "Students & Exams"

DATETIME_FORMAT = "%Y-%m-%d %H:%M"
IDENTITY_RESULTS = ["Pending", "Verified", "Manual Review", "Failed"]
PROCTORING_LEVELS = ["1", "2", "3"]


# =============================================================================
# Shared helpers
# =============================================================================
def show_error(parent, message, title="Error"):
    ui_theme.show_error(parent, message, title=title)


def show_info(parent, message, title="Done"):
    ui_theme.show_info(parent, message, title=title)


def ask_yes_no(parent, message, title="Confirm"):
    return ui_theme.ask_yes_no(parent, message, title=title)


class ValidationError(Exception):
    """Bad user input, caught before any SQL is sent."""


def _fmt(value):
    if value is None:
        return ""
    if isinstance(value, datetime):
        return value.strftime(DATETIME_FORMAT)
    return str(value)


def parse_datetime(text, field, required=True):
    text = (text or "").strip()
    if not text:
        if required:
            raise ValidationError(f"{field} is required (format YYYY-MM-DD HH:MM).")
        return None
    try:
        return datetime.strptime(text, DATETIME_FORMAT)
    except ValueError:
        raise ValidationError(f"{field} must look like 2026-12-21 10:00 (YYYY-MM-DD HH:MM).")


def parse_int(text, field, low=None, high=None):
    text = (text or "").strip()
    if not text:
        raise ValidationError(f"{field} is required.")
    try:
        value = int(text)
    except ValueError:
        raise ValidationError(f"{field} must be a whole number.")
    if (low is not None and value < low) or (high is not None and value > high):
        raise ValidationError(f"{field} must be between {low} and {high}.")
    return value


def parse_decimal(text, field, low, high):
    text = (text or "").strip()
    if not text:
        raise ValidationError(f"{field} is required.")
    try:
        value = round(float(text), 2)
    except ValueError:
        raise ValidationError(f"{field} must be a number.")
    if not (low < value <= high):
        raise ValidationError(f"{field} must be greater than {low} and at most {high}.")
    return value


def required_text(text, field, max_len):
    text = (text or "").strip()
    if not text:
        raise ValidationError(f"{field} is required.")
    if len(text) > max_len:
        raise ValidationError(f"{field} must be at most {max_len} characters.")
    return text


def id_from_choice(choice, field):
    """Combobox values look like '12 - Name'; return 12."""
    try:
        return int(str(choice).split(" - ", 1)[0])
    except (ValueError, IndexError):
        raise ValidationError(f"Please choose a {field} from the list.")


class DataTable(ctk.CTkFrame):
    """Themed ttk.Treeview card with scrollbars and status-aware row tags."""

    def __init__(self, master, on_select=None, height=12):
        super().__init__(
            master,
            fg_color=C.CARD_BG,
            border_width=1,
            border_color=C.BORDER_CARD,
            corner_radius=12,
        )
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        ui_theme.apply_ttk_theme()
        self.tree = ttk.Treeview(
            self, show="headings", height=height, style="Mersad.Treeview", selectmode="browse"
        )
        ui_theme.register_tree(self.tree)

        ysb = ttk.Scrollbar(
            self, orient="vertical", command=self.tree.yview, style="Mersad.Vertical.TScrollbar"
        )
        xsb = ttk.Scrollbar(
            self, orient="horizontal", command=self.tree.xview, style="Mersad.Horizontal.TScrollbar"
        )
        self.tree.configure(yscrollcommand=ysb.set, xscrollcommand=xsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=(8, 0), pady=(8, 0))
        ysb.grid(row=0, column=1, sticky="ns", padx=(0, 6), pady=(8, 0))
        xsb.grid(row=1, column=0, sticky="ew", padx=(8, 0))

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=2, column=0, columnspan=2, sticky="ew", padx=10, pady=(4, 8))
        self.count_label = ctk.CTkLabel(
            footer, text="", font=ui_theme.font_small(), text_color=C.TEXT_MUTED
        )
        self.count_label.pack(side="left")
        ui_theme.make_status_legend(footer).pack(side="right")

        self.columns = []
        if on_select:
            self.tree.bind("<<TreeviewSelect>>", lambda _e: on_select(self.selected()))

    def load(self, columns, rows):
        self.columns = list(columns)
        self.tree.delete(*self.tree.get_children())
        self.tree["columns"] = self.columns
        formatted_rows = [[_fmt(v) for v in row] for row in rows]
        ui_theme.autofit_columns(self.tree, self.columns, formatted_rows)
        for idx, vals in enumerate(formatted_rows):
            tag = ui_theme.classify_row_tag(vals, idx)
            self.tree.insert("", "end", values=vals, tags=(tag,))
        self.count_label.configure(text=f"{len(rows)} row(s)")

    def selected(self):
        """Selected row as {column: value-as-text}, or None."""
        sel = self.tree.selection()
        if not sel:
            return None
        return dict(zip(self.columns, self.tree.item(sel[0], "values")))


def _labeled_entry(parent, row, label, width=230, placeholder=""):
    ctk.CTkLabel(
        parent, text=label, anchor="w", font=ui_theme.font_body(), text_color=C.TEXT_SEC
    ).grid(row=row, column=0, sticky="w", padx=12, pady=5)
    entry = ui_theme.make_entry(parent, width=width, placeholder_text=placeholder)
    entry.grid(row=row, column=1, sticky="ew", padx=12, pady=5)
    return entry


def _labeled_combo(parent, row, label, values, width=230):
    ctk.CTkLabel(
        parent, text=label, anchor="w", font=ui_theme.font_body(), text_color=C.TEXT_SEC
    ).grid(row=row, column=0, sticky="w", padx=12, pady=5)
    combo = ui_theme.make_combo(parent, values, width=width)
    combo.grid(row=row, column=1, sticky="ew", padx=12, pady=5)
    return combo


def _set_entry(entry, value):
    state = entry.cget("state")
    entry.configure(state="normal")
    entry.delete(0, "end")
    if value not in (None, ""):
        entry.insert(0, str(value))
    entry.configure(state=state)


def _form_title(parent, text):
    ctk.CTkLabel(
        parent, text=text, font=ui_theme.font_section(), text_color=C.TEXT
    ).grid(row=0, column=0, columnspan=2, sticky="w", padx=12, pady=(14, 8))


# =============================================================================
# Students tab - SELECT (single table), INSERT, UPDATE
# =============================================================================
class StudentsTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        form = ui_theme.card_frame(self)
        form.grid(row=0, column=0, sticky="nsw", padx=(0, 12), pady=4)
        form.grid_columnconfigure(1, weight=1)
        _form_title(form, "Student")
        self.id_entry = _labeled_entry(form, 1, "Student ID", placeholder="(Auto-generated)")
        self.id_entry.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.name_entry = _labeled_entry(form, 2, "Name *", placeholder="e.g. Nour Hassan")
        self.photo_entry = _labeled_entry(form, 3, "Photo path", placeholder="photos/students/16.jpg")
        ctk.CTkLabel(form, text="Student ID is generated by the database.",
                     font=ui_theme.font_small(), text_color=C.TEXT_MUTED).grid(row=4, column=0, columnspan=2, padx=12, sticky="w")
        ui_theme.make_button(form, "Add Student", self.insert_student, variant="primary").grid(
            row=5, column=0, columnspan=2, sticky="ew", padx=12, pady=(14, 4))
        ui_theme.make_button(form, "Update Selected", self.update_student, variant="accent").grid(
            row=6, column=0, columnspan=2, sticky="ew", padx=12, pady=4)
        ui_theme.make_button(form, "Delete Selected Student", self.delete_student, variant="danger").grid(
            row=7, column=0, columnspan=2, sticky="ew", padx=12, pady=4)
        ui_theme.make_button(form, "Clear", self.clear, variant="secondary").grid(
            row=8, column=0, columnspan=2, sticky="ew", padx=12, pady=(4, 14))

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", pady=4)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        bar = ui_theme.card_frame(right)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        self.search = ui_theme.make_entry(bar, width=280, placeholder_text="Search student by name...")
        self.search.pack(side="left", padx=12, pady=10)
        self.search.bind("<Return>", lambda _e: self.refresh())
        ui_theme.make_button(bar, "Search", self.refresh, variant="primary", width=92, height=32).pack(side="left", padx=(0, 6), pady=10)
        ui_theme.make_button(bar, "Show All", lambda: (self.search.delete(0, "end"), self.refresh()),
                             variant="secondary", width=92, height=32).pack(side="left", pady=10)
        self.table = DataTable(right, on_select=self.on_select)
        self.table.grid(row=1, column=0, sticky="nsew")
        self.refresh()

    def refresh(self):
        term = self.search.get().strip()
        try:
            self.table.load(*db_connection.fetch_all(
                """SELECT student_id AS [Student ID], name AS [Name], photo AS [Photo]
                   FROM Student
                   WHERE (? = '' OR name LIKE '%' + ? + '%')
                   ORDER BY student_id""", (term, term)))
        except DatabaseError as exc:
            show_error(self, str(exc), "Could not load students")

    def on_select(self, row):
        if not row:
            return
        _set_entry(self.id_entry, row["Student ID"])
        _set_entry(self.name_entry, row["Name"])
        _set_entry(self.photo_entry, row["Photo"])

    def clear(self):
        for e in (self.id_entry, self.name_entry, self.photo_entry):
            _set_entry(e, "")
        self.table.tree.selection_remove(self.table.tree.selection())

    def _read_form(self):
        name = required_text(self.name_entry.get(), "Name", 100)
        photo = self.photo_entry.get().strip() or None
        if photo and len(photo) > 260:
            raise ValidationError("Photo path must be at most 260 characters.")
        return name, photo

    def insert_student(self):
        try:
            name, photo = self._read_form()
            with db_connection.transaction() as cur:
                cur.execute("INSERT INTO Student (name, photo) OUTPUT INSERTED.student_id VALUES (?, ?)",
                            name, photo)
                new_id = cur.fetchone()[0]
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as exc:
            return show_error(self, str(exc), "Insert failed")
        show_info(self, f"Student '{name}' added with ID {new_id}.")
        self.clear()
        self.refresh()

    def update_student(self):
        student_id = self.id_entry.get().strip()
        if not student_id:
            return show_error(self, "Select a student in the table first.", "Nothing selected")
        try:
            name, photo = self._read_form()
            count = db_connection.execute(
                "UPDATE Student SET name = ?, photo = ? WHERE student_id = ?",
                (name, photo, int(student_id)))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as exc:
            return show_error(self, str(exc), "Update failed")
        if count == 0:
            show_error(self, f"Student {student_id} no longer exists.", "Update failed")
        else:
            show_info(self, f"Student {student_id} updated.")
        self.refresh()

    def delete_student(self):
        student_id = self.id_entry.get().strip()
        if not student_id:
            return show_error(self, "Select a student in the table first.", "Nothing selected")
        name = self.name_entry.get().strip()
        label = f"'{name}' (ID {student_id})" if name else f"ID {student_id}"
        if not ask_yes_no(self, f"Are you sure you want to delete student {label}?", "Confirm Delete"):
            return
        try:
            count = db_connection.execute(
                "DELETE FROM Student WHERE student_id = ?", (int(student_id),))
        except DatabaseError as exc:
            err_text = str(exc)
            if "REFERENCE" in err_text or "FOREIGN KEY" in err_text or "547" in err_text:
                return show_error(
                    self,
                    f"Cannot delete student {label} because existing records (such as exam sessions, "
                    f"bookings, or integrity cases) reference this student.",
                    "Delete blocked",
                )
            return show_error(self, err_text, "Delete failed")
        if count == 0:
            show_error(self, f"Student {student_id} no longer exists.", "Delete failed")
        else:
            show_info(self, f"Student {label} deleted.")
            self.clear()
        self.refresh()


# =============================================================================
# Exams tab - JOIN view, INSERT (Exam + ExamAllowedMaterial), UPDATE (reschedule)
# =============================================================================
class ExamsTab(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        form = ui_theme.scrollable_card_frame(self, width=380)
        form.grid(row=0, column=0, sticky="nsw", padx=(0, 12), pady=4)
        form.grid_columnconfigure(1, weight=1)
        _form_title(form, "Exam")
        self.id_entry = _labeled_entry(form, 1, "Exam ID", placeholder="(Auto-generated)")
        self.id_entry.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.course_combo = _labeled_combo(form, 2, "Course *", [])
        self.instructor_combo = _labeled_combo(form, 3, "Instructor *", [])
        self.date_entry = _labeled_entry(form, 4, "Exam start *", placeholder="2026-12-21 10:00")
        self.duration_entry = _labeled_entry(form, 5, "Duration (min) *", placeholder="10 - 600")
        self.level_combo = _labeled_combo(form, 6, "Proctoring level *", PROCTORING_LEVELS)
        self.weight_entry = _labeled_entry(form, 7, "Grade weight % *", placeholder="e.g. 40")
        self.materials_entry = _labeled_entry(form, 8, "Allowed materials", placeholder="Calculator; Formula sheet")
        ctk.CTkLabel(form, text="Separate materials with ';'.  Rule BR-01: weight > 30%\nneeds proctoring level 2 or 3.",
                     font=ui_theme.font_small(), text_color=C.TEXT_MUTED, justify="left").grid(
            row=9, column=0, columnspan=2, sticky="w", padx=12, pady=(4, 0))
        ui_theme.make_button(form, "Add Exam", self.insert_exam, variant="primary").grid(
            row=10, column=0, columnspan=2, sticky="ew", padx=12, pady=(14, 4))
        ui_theme.make_button(form, "Update Selected (Reschedule)", self.update_exam, variant="accent").grid(
            row=11, column=0, columnspan=2, sticky="ew", padx=12, pady=4)
        ui_theme.make_button(form, "Clear", self.clear, variant="secondary").grid(
            row=12, column=0, columnspan=2, sticky="ew", padx=12, pady=(4, 12))

        self.table = DataTable(self, on_select=self.on_select)
        self.table.grid(row=0, column=1, sticky="nsew", pady=4)
        self.load_choices()
        self.refresh()

    def load_choices(self):
        try:
            _, courses = db_connection.fetch_all("SELECT course_id, title FROM Course ORDER BY course_id")
            _, instructors = db_connection.fetch_all("SELECT instructor_id, name FROM Instructor ORDER BY name")
        except DatabaseError as exc:
            return show_error(self, str(exc), "Could not load lists")
        self.course_combo.configure(values=[f"{c} - {t}" for c, t in courses] or [""])
        self.instructor_combo.configure(values=[f"{i} - {n}" for i, n in instructors] or [""])

    def refresh(self):
        try:
            self.table.load(*db_connection.fetch_all(
                """SELECT e.exam_id AS [Exam ID], c.course_id AS [Course], c.title AS [Course Title],
                          i.instructor_id AS [Instructor ID], i.name AS [Instructor],
                          e.exam_date AS [Exam Start], e.duration_minutes AS [Duration (min)],
                          e.proctoring_level AS [Level], e.grade_weight_percent AS [Weight %],
                          ISNULL((SELECT STRING_AGG(m.material_name, '; ')
                                    WITHIN GROUP (ORDER BY m.material_name)
                                  FROM ExamAllowedMaterial AS m
                                  WHERE m.exam_id = e.exam_id), '') AS [Allowed Materials]
                   FROM Exam AS e
                   INNER JOIN Course AS c ON c.course_id = e.course_id
                   INNER JOIN Instructor AS i ON i.instructor_id = e.instructor_id
                   ORDER BY e.exam_date"""))
        except DatabaseError as exc:
            show_error(self, str(exc), "Could not load exams")

    def on_select(self, row):
        if not row:
            return
        _set_entry(self.id_entry, row["Exam ID"])
        self.course_combo.set(f"{row['Course']} - {row['Course Title']}")
        self.instructor_combo.set(f"{row['Instructor ID']} - {row['Instructor']}")
        _set_entry(self.date_entry, row["Exam Start"])
        _set_entry(self.duration_entry, row["Duration (min)"])
        self.level_combo.set(row["Level"])
        _set_entry(self.weight_entry, row["Weight %"])
        _set_entry(self.materials_entry, row["Allowed Materials"])

    def clear(self):
        for e in (self.id_entry, self.date_entry, self.duration_entry, self.weight_entry, self.materials_entry):
            _set_entry(e, "")
        for c in (self.course_combo, self.instructor_combo, self.level_combo):
            c.set("")
        self.table.tree.selection_remove(self.table.tree.selection())

    def _read_form(self):
        course_choice = self.course_combo.get()
        if " - " not in course_choice:
            raise ValidationError("Please choose a Course from the list.")
        course_id = course_choice.split(" - ", 1)[0]
        instructor_id = id_from_choice(self.instructor_combo.get(), "Instructor")
        exam_date = parse_datetime(self.date_entry.get(), "Exam start")
        duration = parse_int(self.duration_entry.get(), "Duration", 10, 600)
        if self.level_combo.get() not in PROCTORING_LEVELS:
            raise ValidationError("Please choose a proctoring level (1, 2 or 3).")
        level = int(self.level_combo.get())
        weight = parse_decimal(self.weight_entry.get(), "Grade weight %", 0, 100)
        if weight > 30 and level < 2:
            raise ValidationError("BR-01: an exam worth more than 30% must use proctoring level 2 or 3.")
        materials = []
        for part in self.materials_entry.get().split(";"):
            part = part.strip()
            if part and part.lower() not in [m.lower() for m in materials]:
                if len(part) > 100:
                    raise ValidationError("Each allowed material must be at most 100 characters.")
                materials.append(part)
        return course_id, instructor_id, exam_date, duration, level, weight, materials

    def insert_exam(self):
        try:
            course_id, instructor_id, exam_date, duration, level, weight, materials = self._read_form()
            # One transaction: the exam and its allowed materials are saved together or not at all.
            with db_connection.transaction() as cur:
                cur.execute(
                    """INSERT INTO Exam (course_id, instructor_id, exam_date, duration_minutes,
                                         proctoring_level, grade_weight_percent)
                       OUTPUT INSERTED.exam_id
                       VALUES (?, ?, ?, ?, ?, ?)""",
                    course_id, instructor_id, exam_date, duration, level, weight)
                exam_id = cur.fetchone()[0]
                for material in materials:
                    cur.execute("INSERT INTO ExamAllowedMaterial (exam_id, material_name) VALUES (?, ?)",
                                exam_id, material)
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as exc:
            return show_error(self, str(exc), "Insert failed")
        show_info(self, f"Exam {exam_id} added for {course_id} with {len(materials)} allowed material(s).")
        self.clear()
        self.refresh()

    def update_exam(self):
        exam_id = self.id_entry.get().strip()
        if not exam_id:
            return show_error(self, "Select an exam in the table first.", "Nothing selected")
        try:
            course_id, instructor_id, exam_date, duration, level, weight, materials = self._read_form()
            exam_id = int(exam_id)
            with db_connection.transaction() as cur:
                cur.execute(
                    """UPDATE Exam
                       SET course_id = ?, instructor_id = ?, exam_date = ?, duration_minutes = ?,
                           proctoring_level = ?, grade_weight_percent = ?
                       WHERE exam_id = ?""",
                    course_id, instructor_id, exam_date, duration, level, weight, exam_id)
                if cur.rowcount == 0:
                    raise ValidationError(f"Exam {exam_id} no longer exists.")
                # replace the allowed-material list
                cur.execute("DELETE FROM ExamAllowedMaterial WHERE exam_id = ?", exam_id)
                for material in materials:
                    cur.execute("INSERT INTO ExamAllowedMaterial (exam_id, material_name) VALUES (?, ?)",
                                exam_id, material)
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as exc:
            return show_error(self, str(exc), "Update failed")
        show_info(self, f"Exam {exam_id} updated.")
        self.refresh()


# =============================================================================
# Exam Sessions tab - JOIN view with filter, INSERT (register), UPDATE (times/result)
# =============================================================================
class SessionsTab(ctk.CTkFrame):
    ALL_EXAMS = "All exams"

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        form = ui_theme.scrollable_card_frame(self, width=380)
        form.grid(row=0, column=0, sticky="nsw", padx=(0, 12), pady=4)
        form.grid_columnconfigure(1, weight=1)
        _form_title(form, "Exam Session")
        self.id_entry = _labeled_entry(form, 1, "Session ID", placeholder="(Auto-generated)")
        self.id_entry.configure(state="disabled", fg_color=C.INPUT_DISABLED_BG)
        self.student_combo = _labeled_combo(form, 2, "Student *", [])
        self.exam_combo = _labeled_combo(form, 3, "Exam *", [])
        self.start_entry = _labeled_entry(form, 4, "Start time", placeholder="2026-12-21 10:00")
        self.end_entry = _labeled_entry(form, 5, "End time", placeholder="2026-12-21 12:00")
        self.result_combo = _labeled_combo(form, 6, "Identity check", IDENTITY_RESULTS)
        self.result_combo.set("Pending")
        ctk.CTkLabel(form, text="Leave start/end empty for a session that has\nnot started. A session with an end time is completed.",
                     font=ui_theme.font_small(), text_color=C.TEXT_MUTED, justify="left").grid(
            row=7, column=0, columnspan=2, sticky="w", padx=12, pady=(4, 0))
        ui_theme.make_button(form, "Register for Exam (Insert)", self.insert_session, variant="primary").grid(
            row=8, column=0, columnspan=2, sticky="ew", padx=12, pady=(14, 4))
        ui_theme.make_button(form, "Update Selected", self.update_session, variant="accent").grid(
            row=9, column=0, columnspan=2, sticky="ew", padx=12, pady=4)
        ui_theme.make_button(form, "Clear", self.clear, variant="secondary").grid(
            row=10, column=0, columnspan=2, sticky="ew", padx=12, pady=(4, 12))

        right = ctk.CTkFrame(self, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", pady=4)
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        bar = ui_theme.card_frame(right)
        bar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ctk.CTkLabel(bar, text="Filter by Exam:", font=ui_theme.font_bold(), text_color=C.TEXT_SEC).pack(
            side="left", padx=(12, 8), pady=10)
        self.filter_combo = ui_theme.make_combo(bar, [""], width=360, command=lambda _v: self.refresh())
        self.filter_combo.pack(side="left", pady=10)
        self.table = DataTable(right, on_select=self.on_select)
        self.table.grid(row=1, column=0, sticky="nsew")
        self.load_choices()
        self.refresh()

    def load_choices(self):
        try:
            _, students = db_connection.fetch_all("SELECT student_id, name FROM Student ORDER BY name")
            _, exams = db_connection.fetch_all(
                """SELECT e.exam_id, e.course_id, e.exam_date
                   FROM Exam AS e ORDER BY e.exam_date""")
        except DatabaseError as exc:
            return show_error(self, str(exc), "Could not load lists")
        self.student_combo.configure(values=[f"{i} - {n}" for i, n in students] or [""])
        exam_values = [f"{i} - {c} on {_fmt(d)}" for i, c, d in exams]
        self.exam_combo.configure(values=exam_values or [""])
        self.filter_combo.configure(values=[self.ALL_EXAMS] + exam_values)
        self.filter_combo.set(self.ALL_EXAMS)

    def refresh(self):
        choice = self.filter_combo.get()
        exam_filter = None if choice in ("", self.ALL_EXAMS) else int(choice.split(" - ", 1)[0])
        try:
            self.table.load(*db_connection.fetch_all(
                """SELECT es.session_id AS [Session ID],
                          s.student_id AS [Student ID], s.name AS [Student],
                          e.exam_id AS [Exam ID], c.course_id AS [Course], e.exam_date AS [Exam Start],
                          es.start_time AS [Start Time], es.end_time AS [End Time],
                          CASE WHEN es.end_time IS NOT NULL THEN 'Completed'
                               WHEN es.start_time IS NOT NULL THEN 'In Progress'
                               ELSE 'Not Started' END AS [State],
                          es.identity_check_result AS [Identity Check],
                          (SELECT COUNT(*) FROM ExamSessionAccommodation AS a
                           WHERE a.session_id = es.session_id) AS [Accommodations]
                   FROM ExamSession AS es
                   INNER JOIN Student AS s ON s.student_id = es.student_id
                   INNER JOIN Exam AS e    ON e.exam_id = es.exam_id
                   INNER JOIN Course AS c  ON c.course_id = e.course_id
                   WHERE (? IS NULL OR es.exam_id = ?)
                   ORDER BY e.exam_date, s.name""", (exam_filter, exam_filter)))
        except DatabaseError as exc:
            show_error(self, str(exc), "Could not load sessions")

    def on_select(self, row):
        if not row:
            return
        _set_entry(self.id_entry, row["Session ID"])
        self.student_combo.set(f"{row['Student ID']} - {row['Student']}")
        self.exam_combo.set(f"{row['Exam ID']} - {row['Course']} on {row['Exam Start']}")
        _set_entry(self.start_entry, row["Start Time"])
        _set_entry(self.end_entry, row["End Time"])
        self.result_combo.set(row["Identity Check"])

    def clear(self):
        for e in (self.id_entry, self.start_entry, self.end_entry):
            _set_entry(e, "")
        self.student_combo.set("")
        self.exam_combo.set("")
        self.result_combo.set("Pending")
        self.table.tree.selection_remove(self.table.tree.selection())

    def _read_times(self):
        start = parse_datetime(self.start_entry.get(), "Start time", required=False)
        end = parse_datetime(self.end_entry.get(), "End time", required=False)
        if end and not start:
            raise ValidationError("A session cannot have an end time without a start time.")
        if start and end and end <= start:
            raise ValidationError("End time must be after start time.")
        result = self.result_combo.get()
        if result not in IDENTITY_RESULTS:
            raise ValidationError("Please choose an identity check result.")
        return start, end, result

    def insert_session(self):
        try:
            student_id = id_from_choice(self.student_combo.get(), "Student")
            exam_id = id_from_choice(self.exam_combo.get(), "Exam")
            start, end, result = self._read_times()
            dup = db_connection.fetch_one(
                "SELECT COUNT(*) FROM ExamSession WHERE student_id = ? AND exam_id = ? AND end_time IS NULL",
                (student_id, exam_id))
            if dup and dup[0] > 0 and not ask_yes_no(
                    self, "This student already has an open session for this exam.\nRegister another one anyway?"):
                return
            with db_connection.transaction() as cur:
                cur.execute(
                    """INSERT INTO ExamSession (student_id, exam_id, start_time, end_time, identity_check_result)
                       OUTPUT INSERTED.session_id VALUES (?, ?, ?, ?, ?)""",
                    student_id, exam_id, start, end, result)
                new_id = cur.fetchone()[0]
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as exc:
            return show_error(self, str(exc), "Insert failed")
        show_info(self, f"Session {new_id} created.")
        self.clear()
        self.refresh()

    def update_session(self):
        session_id = self.id_entry.get().strip()
        if not session_id:
            return show_error(self, "Select a session in the table first.", "Nothing selected")
        try:
            start, end, result = self._read_times()
            count = db_connection.execute(
                """UPDATE ExamSession
                   SET start_time = ?, end_time = ?, identity_check_result = ?
                   WHERE session_id = ?""",
                (start, end, result, int(session_id)))
        except ValidationError as exc:
            return show_error(self, str(exc), "Invalid input")
        except DatabaseError as exc:
            return show_error(self, str(exc), "Update failed")
        if count == 0:
            show_error(self, f"Session {session_id} no longer exists.", "Update failed")
        else:
            show_info(self, f"Session {session_id} updated.")
        self.refresh()


# =============================================================================
# Instructor Schedule tab - Q07 (Instructor + Exam + Course JOIN)
# =============================================================================
class InstructorScheduleTab(ctk.CTkFrame):
    ALL = "All instructors"

    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)
        bar = ui_theme.card_frame(self)
        bar.grid(row=0, column=0, sticky="ew", pady=(4, 10))
        ctk.CTkLabel(bar, text="Instructor:", font=ui_theme.font_bold(), text_color=C.TEXT_SEC).pack(
            side="left", padx=(12, 8), pady=10)
        self.combo = ui_theme.make_combo(bar, [""], width=300, command=lambda _v: self.refresh())
        self.combo.pack(side="left", pady=10)
        self.upcoming = ctk.CTkCheckBox(
            bar,
            text="Upcoming only",
            command=self.refresh,
            font=ui_theme.font_body(),
            text_color=C.TEXT,
            fg_color=C.PRIMARY,
            hover_color=C.PRIMARY_HOVER,
            border_color=C.BORDER_INPUT,
        )
        self.upcoming.pack(side="left", padx=14, pady=10)
        self.table = DataTable(self)
        self.table.grid(row=1, column=0, sticky="nsew")
        try:
            _, rows = db_connection.fetch_all("SELECT instructor_id, name FROM Instructor ORDER BY name")
        except DatabaseError as exc:
            rows = []
            show_error(self, str(exc), "Could not load instructors")
        self.combo.configure(values=[self.ALL] + [f"{i} - {n}" for i, n in rows])
        self.combo.set(self.ALL)
        self.refresh()

    def refresh(self):
        choice = self.combo.get()
        instructor_id = None if choice in ("", self.ALL) else int(choice.split(" - ", 1)[0])
        upcoming = 1 if self.upcoming.get() else 0
        try:
            self.table.load(*db_connection.fetch_all(
                """SELECT i.name AS [Instructor], c.course_id AS [Course Code], c.title AS [Course Title],
                          e.exam_id AS [Exam ID], e.exam_date AS [Exam Start],
                          DATEADD(MINUTE, e.duration_minutes, e.exam_date) AS [Exam End],
                          e.duration_minutes AS [Duration (min)], e.proctoring_level AS [Level],
                          e.grade_weight_percent AS [Weight %],
                          CASE WHEN e.exam_date > SYSDATETIME() THEN 'Upcoming' ELSE 'Completed' END AS [Status]
                   FROM Instructor AS i
                   INNER JOIN Exam AS e   ON e.instructor_id = i.instructor_id
                   INNER JOIN Course AS c ON c.course_id = e.course_id
                   WHERE (? IS NULL OR i.instructor_id = ?)
                     AND (? = 0 OR e.exam_date > SYSDATETIME())
                   ORDER BY i.name, e.exam_date""", (instructor_id, instructor_id, upcoming)))
        except DatabaseError as exc:
            show_error(self, str(exc), "Could not load schedule")


# =============================================================================
# Module frame loaded by main.py
# =============================================================================
class ModuleFrame(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master, fg_color="transparent")
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        tabs = ui_theme.make_tabview(self)
        tabs.grid(row=0, column=0, sticky="nsew")
        builders = [("Students", StudentsTab), ("Exams", ExamsTab),
                    ("Exam Sessions", SessionsTab), ("Instructor Schedule", InstructorScheduleTab)]
        self.tabs = {}
        for name, cls in builders:
            page = tabs.add(name)
            page.grid_columnconfigure(0, weight=1)
            page.grid_rowconfigure(0, weight=1)
            self.tabs[name] = cls(page)
            self.tabs[name].grid(row=0, column=0, sticky="nsew", padx=8, pady=8)
        # Lists depend on other tabs (new students / exams) - reload them when a tab is opened.
        tabs.configure(command=lambda: self._on_tab(tabs.get()))

    def _on_tab(self, name):
        tab = self.tabs[name]
        if hasattr(tab, "load_choices"):
            tab.load_choices()
        tab.refresh()


if __name__ == "__main__":
    # Run this module on its own for testing:  python student_exam_management.py
    app = ctk.CTk()
    app.title("MERSAD - " + MODULE_TITLE)
    app.geometry("1300x760")
    app.grid_columnconfigure(0, weight=1)
    app.grid_rowconfigure(0, weight=1)
    ModuleFrame(app).grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
    app.mainloop()
