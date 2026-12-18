/* =====================================================================
   MERSAD - AI-Assisted Exam Proctoring with Human Review
   C-DE312 Introduction to Database Systems - Fall 2026 - Team 22
   File   : 01_Create_Core_Tables.sql
   Owner  : Member 1 (Core Database & Exam Management)
   Tables : Instructor, Course, Student, Exam, Accommodation,
            ExamSession, ExamSessionAccommodation, ConsentRecord
            (ExamAllowedMaterial is created in 04_Create_ExamAllowedMaterial.sql)
   Source : Deliverable 1 Chen ERD + Entity Data Dictionary (attribute names
            are used exactly as approved; FK columns are added only where an
            ERD relationship requires them).

   ER-to-relational mapping decisions for this file
   ------------------------------------------------
   Has_Exam          Course 1 : N Exam          -> Exam.course_id      (NOT NULL, Exam total)
   Schedules         Instructor 1 : N Exam      -> Exam.instructor_id  (NOT NULL, Exam total)
   Participates_In   Student 1 : N ExamSession  -> ExamSession.student_id (NOT NULL, session total)
   Has_Session       Exam 1 : N ExamSession     -> ExamSession.exam_id    (NOT NULL, session total)
   Assigned_To       Proctor 1 : N ExamSession  -> ExamSession.proctor_id (NULL allowed)
                     The FK constraint to Proctor is added by Member 2 at the end of
                     02_Create_Monitoring_Tables.sql, because Proctor is created there.
   Has_Accommodation Student 1 : N Accommodation-> Accommodation.student_id
   Applies_To        Accommodation M : N ExamSession -> junction table ExamSessionAccommodation
   Has_Consent       ExamSession 1 : N ConsentRecord -> ConsentRecord.session_id (NOT NULL, consent total)
                     (the student who consented is reached through the session, so no
                     redundant ConsentRecord.student_id is stored)

   Data types: DATETIME2 for every date/time (never TIMESTAMP).
   Business rules enforced here: BR-01 (grade weight > 30% => proctoring level >= 2),
   proctoring levels 1-3, review/approval status domains, end_time after start_time.
   ===================================================================== */

USE MERSAD_DB;
GO

/* ---------------------------------------------------------------------
   1) Instructor  (no dependencies)
   --------------------------------------------------------------------- */
CREATE TABLE Instructor (
    instructor_id   INT IDENTITY(1,1)   NOT NULL,
    name            NVARCHAR(100)       NOT NULL,

    CONSTRAINT PK_Instructor PRIMARY KEY (instructor_id),
    CONSTRAINT CK_Instructor_Name CHECK (LEN(LTRIM(RTRIM(name))) > 0)
);
GO

/* ---------------------------------------------------------------------
   2) Course  (no dependencies)
   course_id is the university course code, e.g. 'CDE312'.
   --------------------------------------------------------------------- */
CREATE TABLE Course (
    course_id       VARCHAR(10)         NOT NULL,
    title           NVARCHAR(150)       NOT NULL,

    CONSTRAINT PK_Course PRIMARY KEY (course_id),
    CONSTRAINT UQ_Course_Title UNIQUE (title),
    CONSTRAINT CK_Course_Id CHECK (LEN(course_id) >= 3)
);
GO

/* ---------------------------------------------------------------------
   3) Student  (no dependencies)
   photo stores a file path / URI to the profile photo (media is kept
   outside SQL Server, same rule as Recording.file_reference).
   --------------------------------------------------------------------- */
CREATE TABLE Student (
    student_id      INT IDENTITY(1,1)   NOT NULL,
    name            NVARCHAR(100)       NOT NULL,
    photo           NVARCHAR(260)       NULL,

    CONSTRAINT PK_Student PRIMARY KEY (student_id),
    CONSTRAINT CK_Student_Name CHECK (LEN(LTRIM(RTRIM(name))) > 0)
);
GO

/* ---------------------------------------------------------------------
   4) Exam  (depends on Course, Instructor)
   allowed_materials (multivalued) is NOT a column here - it is normalized
   into ExamAllowedMaterial (04_Create_ExamAllowedMaterial.sql).
   --------------------------------------------------------------------- */
CREATE TABLE Exam (
    exam_id                 INT IDENTITY(1,1)   NOT NULL,
    course_id               VARCHAR(10)         NOT NULL,   -- Has_Exam
    instructor_id           INT                 NOT NULL,   -- Schedules
    exam_date               DATETIME2(0)        NOT NULL,   -- date and start time
    duration_minutes        INT                 NOT NULL,
    proctoring_level        TINYINT             NOT NULL
        CONSTRAINT DF_Exam_ProctoringLevel DEFAULT (1),
    grade_weight_percent    DECIMAL(5,2)        NOT NULL,

    CONSTRAINT PK_Exam PRIMARY KEY (exam_id),
    CONSTRAINT FK_Exam_Course FOREIGN KEY (course_id)
        REFERENCES Course (course_id) ON UPDATE CASCADE,
    CONSTRAINT FK_Exam_Instructor FOREIGN KEY (instructor_id)
        REFERENCES Instructor (instructor_id),
    CONSTRAINT CK_Exam_Duration CHECK (duration_minutes BETWEEN 10 AND 600),
    CONSTRAINT CK_Exam_ProctoringLevel CHECK (proctoring_level IN (1, 2, 3)),
    CONSTRAINT CK_Exam_GradeWeight CHECK (grade_weight_percent > 0 AND grade_weight_percent <= 100),
    -- BR-01: exams worth more than 30% must use proctoring Level 2 or 3
    CONSTRAINT CK_Exam_BR01_LevelForWeight CHECK (grade_weight_percent <= 30 OR proctoring_level >= 2)
);
GO

/* ---------------------------------------------------------------------
   5) Accommodation  (depends on Student)
   adjustment_value = numeric adjustment, e.g. extra minutes for 'Extra Time'.
   --------------------------------------------------------------------- */
CREATE TABLE Accommodation (
    accommodation_id    INT IDENTITY(1,1)   NOT NULL,
    student_id          INT                 NOT NULL,   -- Has_Accommodation
    accommodation_type  VARCHAR(30)         NOT NULL,
    adjustment_value    INT                 NULL,
    approval_status     VARCHAR(10)         NOT NULL
        CONSTRAINT DF_Accommodation_Status DEFAULT ('Pending'),

    CONSTRAINT PK_Accommodation PRIMARY KEY (accommodation_id),
    CONSTRAINT FK_Accommodation_Student FOREIGN KEY (student_id)
        REFERENCES Student (student_id) ON DELETE CASCADE,
    CONSTRAINT CK_Accommodation_Type CHECK (accommodation_type IN
        ('Extra Time', 'Rest Breaks', 'Screen Reader', 'Large Print', 'Separate Room', 'Other')),
    CONSTRAINT CK_Accommodation_Adjustment CHECK (adjustment_value IS NULL OR adjustment_value BETWEEN 0 AND 300),
    CONSTRAINT CK_Accommodation_Status CHECK (approval_status IN ('Pending', 'Approved', 'Rejected'))
);
GO

/* ---------------------------------------------------------------------
   6) ExamSession  (depends on Student, Exam; proctor FK added in script 02)
   A session is "completed" when end_time is set (used by Q03).
   --------------------------------------------------------------------- */
CREATE TABLE ExamSession (
    session_id              INT IDENTITY(1,1)   NOT NULL,
    student_id              INT                 NOT NULL,   -- Participates_In
    exam_id                 INT                 NOT NULL,   -- Has_Session
    proctor_id              INT                 NULL,       -- Assigned_To (FK added in 02)
    start_time              DATETIME2(0)        NULL,
    end_time                DATETIME2(0)        NULL,
    identity_check_result   VARCHAR(15)         NOT NULL
        CONSTRAINT DF_ExamSession_IdentityResult DEFAULT ('Pending'),

    CONSTRAINT PK_ExamSession PRIMARY KEY (session_id),
    CONSTRAINT FK_ExamSession_Student FOREIGN KEY (student_id)
        REFERENCES Student (student_id),
    CONSTRAINT FK_ExamSession_Exam FOREIGN KEY (exam_id)
        REFERENCES Exam (exam_id),
    CONSTRAINT CK_ExamSession_IdentityResult CHECK (identity_check_result IN
        ('Pending', 'Verified', 'Manual Review', 'Failed')),
    -- a session cannot end before it starts, and cannot end without starting
    CONSTRAINT CK_ExamSession_Times CHECK (
        end_time IS NULL OR (start_time IS NOT NULL AND end_time > start_time))
);
GO

/* ---------------------------------------------------------------------
   7) ExamSessionAccommodation  (junction for M:N Applies_To)
   Which approved accommodations were applied to which exam session.
   --------------------------------------------------------------------- */
CREATE TABLE ExamSessionAccommodation (
    session_id          INT     NOT NULL,
    accommodation_id    INT     NOT NULL,

    CONSTRAINT PK_ExamSessionAccommodation PRIMARY KEY (session_id, accommodation_id),
    CONSTRAINT FK_ESA_ExamSession FOREIGN KEY (session_id)
        REFERENCES ExamSession (session_id) ON DELETE CASCADE,
    -- NO ACTION here: SQL Server forbids a second cascade path from Student
    CONSTRAINT FK_ESA_Accommodation FOREIGN KEY (accommodation_id)
        REFERENCES Accommodation (accommodation_id)
);
GO

/* ---------------------------------------------------------------------
   8) ConsentRecord  (depends on ExamSession)
   --------------------------------------------------------------------- */
CREATE TABLE ConsentRecord (
    consent_id          INT IDENTITY(1,1)   NOT NULL,
    session_id          INT                 NOT NULL,   -- Has_Consent
    consent_datetime    DATETIME2(0)        NOT NULL
        CONSTRAINT DF_ConsentRecord_DateTime DEFAULT (SYSDATETIME()),
    consent_status      VARCHAR(10)         NOT NULL,
    notice_version      VARCHAR(20)         NOT NULL,
    data_scope          NVARCHAR(200)       NOT NULL,

    CONSTRAINT PK_ConsentRecord PRIMARY KEY (consent_id),
    CONSTRAINT FK_ConsentRecord_ExamSession FOREIGN KEY (session_id)
        REFERENCES ExamSession (session_id) ON DELETE CASCADE,
    CONSTRAINT CK_ConsentRecord_Status CHECK (consent_status IN ('Given', 'Declined', 'Withdrawn')),
    -- one record per notice version per session (re-consent needs a new notice version)
    CONSTRAINT UQ_ConsentRecord_SessionNotice UNIQUE (session_id, notice_version)
);
GO

PRINT '01_Create_Core_Tables.sql: 8 core tables created.';
GO
