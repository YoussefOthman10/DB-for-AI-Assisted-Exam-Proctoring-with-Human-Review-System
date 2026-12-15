# MERSAD Deliverable 2: Member 1 notes (schema, handoff, how to run)

Source material for `Database_Implementation.pdf`, `SQL_Query_Explanations.pdf`, `GUI_Documentation.pdf` and `Testing_Report.pdf`.

## 1. Build order (run in SSMS, in this order)

1. `02_SQL/Database_Setup/00_Create_Database.sql` (creates `MERSAD_DB`; it drops the database first if one exists)
2. `01_Create_Core_Tables.sql` (Member 1)
3. `02_Create_Monitoring_Tables.sql` (Member 2)
4. `03_Create_Integrity_Tables.sql` (Member 3)
5. `04_Create_ExamAllowedMaterial.sql` (Member 1)
6. `02_SQL/Sample_Data/01_Core_Sample_Data.sql`, then `02_...`, then `03_...`
7. `02_SQL/Queries/Q01` to `Q08`, then `02_SQL/Testing/*.sql`

## 2. Member 1 relations (exact names for everyone's SQL and Python)

| Table | Columns (PK **bold**, FK in *italics*) |
|---|---|
| Instructor | **instructor_id** INT IDENTITY, name |
| Course | **course_id** VARCHAR(10) (code such as `CDE312`), title UNIQUE |
| Student | **student_id** INT IDENTITY, name, photo (file path, NULL allowed) |
| Exam | **exam_id** INT IDENTITY, *course_id*, *instructor_id*, exam_date DATETIME2, duration_minutes, proctoring_level (1-3, default 1), grade_weight_percent |
| ExamAllowedMaterial | **exam_id**, **material_name** (*exam_id* → Exam, ON DELETE CASCADE) |
| Accommodation | **accommodation_id**, *student_id*, accommodation_type, adjustment_value, approval_status (default `Pending`) |
| ExamSession | **session_id**, *student_id*, *exam_id*, *proctor_id* (NULL allowed), start_time, end_time, identity_check_result (default `Pending`) |
| ExamSessionAccommodation | **session_id**, **accommodation_id** (junction table for the M:N Applies_To) |
| ConsentRecord | **consent_id**, *session_id*, consent_datetime (default now), consent_status, notice_version, data_scope; UNIQUE(session_id, notice_version) |

The database now has **26 relations**: the 24 ERD entities, ExamAllowedMaterial, and the ExamSessionAccommodation junction. The team plan said 25, but Youssef approved the junction table so that the M:N Applies_To relationship is mapped correctly. `Team_Responsibilities.pdf` and the other documents should say 26.

### ER-to-relational decisions
- **Has_Exam / Schedules (1:N):** FKs `Exam.course_id` and `Exam.instructor_id`, both NOT NULL because Exam has total participation.
- **Participates_In / Has_Session (1:N):** `ExamSession.student_id` and `ExamSession.exam_id`, both NOT NULL.
- **Has_Accommodation:** Student 1:N Accommodation, stored as `Accommodation.student_id`, because each accommodation record has its own approval status for one student.
- **Applies_To (M:N):** stored in the junction table `ExamSessionAccommodation`.
- **Has_Consent (1:N):** `ConsentRecord.session_id`. The student is reached through the session, so there is no `student_id` column (that would be a transitive dependency).
- **Assigned_To:** `ExamSession.proctor_id`, NULL allowed. **Member 2:** add this at the end of `02_Create_Monitoring_Tables.sql`, after `Proctor` is created:
  ```sql
  ALTER TABLE ExamSession ADD CONSTRAINT FK_ExamSession_Proctor
      FOREIGN KEY (proctor_id) REFERENCES Proctor (proctor_id);
  ```
- **Multivalued `allowed_materials`:** stored in ExamAllowedMaterial, with one row per material (1NF).
- **"Completed session":** `end_time IS NOT NULL`. Q03 should use this rule, because the ERD has no status column.
- **BR-01** is enforced in the database by `CK_Exam_BR01_LevelForWeight`. An exam with a weight above 30% must use proctoring level 2 or 3.

### Stable sample IDs for Member 2 and Member 3
Student 1-15, Instructor 1-6, Exam 1-10, ExamSession 1-24. Sessions 1-18 are completed, 19-21 started but have no end time, and 22-24 have not started. Exams 3, 5 and 7 are upcoming finals, which suit testing-center bookings. Set `ExamSession.proctor_id` with an UPDATE after inserting Proctor rows.

### Columns Member 1 expects from Member 2 (used by Q05)
`SystemCheck(check_id, session_id → ExamSession, check_time, camera_status, microphone_status, browser_status, network_status, overall_result)`. These are the data dictionary names. If Member 2 changes any of them, Q05 must change too.

## 3. Queries (Member 1)
- **Q05 Student System Check Details:** a three-table INNER JOIN, Student → ExamSession (Participates_In) → SystemCheck (Runs_Check). It returns one row per system check with the student, session and each component's status, ordered so that retries appear in sequence.
- **Q07 Instructor Exam Schedule:** a three-table INNER JOIN, Instructor → Exam (Schedules) ← Course (Has_Exam). The end time is derived with `DATEADD(MINUTE, duration_minutes, exam_date)`, and each exam is labelled Upcoming or Completed against `SYSDATETIME()`.

The full explanations are in the comment header of each `.sql` file.

## 4. GUI (application folder `03_Application`)

**Setup:**
```
pip install -r requirements.txt
```
You also need "ODBC Driver 18 for SQL Server" installed.

**Connection** is set with environment variables, so no password is stored in the code:
- `MERSAD_SERVER`: default `localhost`. For SQL Express, use `localhost\SQLEXPRESS`.
- `MERSAD_DATABASE`: default `MERSAD_DB`.
- `MERSAD_USER` and `MERSAD_PASSWORD`: optional. If they are empty, Windows Authentication is used.

**Run** with `python main.py`. To test Member 1's module on its own, run `python student_exam_management.py`.

**Module contract (Member 2 and Member 3):** each module file defines `MODULE_TITLE` and `class ModuleFrame(customtkinter.CTkFrame)` whose constructor takes `(master)`. All SQL goes through `db_connection`:
- `fetch_all(sql, params)` returns `(columns, rows)`.
- `execute(sql, params)` returns the number of affected rows and commits or rolls back.
- `with transaction() as cur:` runs multi-step work as one transaction.
- `DatabaseError` carries an error message that is safe to show to the user.

`DataTable`, `show_error` and `show_info` can be imported from `student_exam_management`.

`main.py` shows a placeholder page for any module that is not delivered yet, so the app always starts.

**Member 1 GUI operations:**

| Requirement | Where |
|---|---|
| INSERT (table 1 of 2) | Students tab → Add Student (`INSERT INTO Student`) |
| INSERT (extra) | Exams tab → Add Exam (Exam and ExamAllowedMaterial in one transaction); Sessions tab → Register for Exam |
| UPDATE with condition (table 1 of 2) | Exams tab → Update Selected (`UPDATE Exam ... WHERE exam_id = ?`) |
| UPDATE (extra) | Students tab (`WHERE student_id = ?`); Sessions tab (`WHERE session_id = ?`) |
| SELECT from one table | Students tab: list and name search |
| SELECT with JOIN | Exams tab (Exam, Course, Instructor); Sessions tab (ExamSession, Student, Exam, Course, with exam filter); Instructor Schedule tab (Q07) |
| Validation | Required fields, number ranges, date format, BR-01, and end time after start time, all checked before any SQL runs. Database errors are rolled back and shown as readable messages. |

## 5. Test status (14 Dec 2026, SQL Server 2022)
- The 00, 01 and 04 scripts and the core sample data built cleanly. Member 2's tables were replaced by a test-only stub with the data-dictionary columns.
- `Database_Integrity_Tests.sql` [M1]: T01-T14 PASS, 0 orphan rows.
- `Query_Validation.sql` [M1]: V05a, V05b and V07a-c PASS.
- The GUI was driven end to end: insert, update and invalid input for Students, Exams and Sessions, plus the filters and Q07 view. All passed.
- Still to do: rerun everything once Member 2's real `02_Create_Monitoring_Tables.sql` is in, and take the SSMS and GUI screenshots for `06_Evidence/` on your own PC.
