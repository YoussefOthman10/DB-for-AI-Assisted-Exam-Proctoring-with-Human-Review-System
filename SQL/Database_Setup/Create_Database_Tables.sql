-- Creating all of the database tables


USE MersadDB;
GO


-- Instructor Table
CREATE TABLE Instructor (
    instructor_id   INT IDENTITY(1,1)   NOT NULL,
    name            NVARCHAR(100)       NOT NULL,

    CONSTRAINT PK_Instructor PRIMARY KEY (instructor_id),
    CONSTRAINT CK_Instructor_Name CHECK (LEN(LTRIM(RTRIM(name))) > 0)
);
GO


-- Course Table
CREATE TABLE Course (
    course_id       VARCHAR(10)         NOT NULL,
    title           NVARCHAR(150)       NOT NULL,

    CONSTRAINT PK_Course PRIMARY KEY (course_id),
    CONSTRAINT UQ_Course_Title UNIQUE (title),
    CONSTRAINT CK_Course_Id CHECK (LEN(course_id) >= 3)
);
GO


-- Student Table
CREATE TABLE Student (
    student_id      INT IDENTITY(1,1)   NOT NULL,
    name            NVARCHAR(100)       NOT NULL,
    photo           NVARCHAR(260)       NULL,

    CONSTRAINT PK_Student PRIMARY KEY (student_id),
    CONSTRAINT CK_Student_Name CHECK (LEN(LTRIM(RTRIM(name))) > 0)
);
GO


-- Exam Table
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
    -- exams worth more than 30% must use proctoring Level 2 or 3
    CONSTRAINT CK_Exam_BR01_LevelForWeight CHECK (grade_weight_percent <= 30 OR proctoring_level >= 2)
);
GO


-- ExamAllowedMaterial Table
CREATE TABLE ExamAllowedMaterial (
    exam_id         INT             NOT NULL,
    material_name   NVARCHAR(100)   NOT NULL,

    -- composite key: the owner's key + the multivalued attribute value
    CONSTRAINT PK_ExamAllowedMaterial PRIMARY KEY (exam_id, material_name),
    -- materials have no meaning without their exam: delete them with it
    CONSTRAINT FK_ExamAllowedMaterial_Exam FOREIGN KEY (exam_id)
        REFERENCES Exam (exam_id) ON DELETE CASCADE,
    CONSTRAINT CK_ExamAllowedMaterial_Name CHECK (LEN(LTRIM(RTRIM(material_name))) > 0)
);
GO


-- Accomodation Table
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


-- Procotor Table
CREATE TABLE Proctor (
    proctor_id  INT IDENTITY(1,1)   PRIMARY KEY,
    name        NVARCHAR(100)       NOT NULL
);
GO


-- ExamSession Table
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
    CONSTRAINT FK_ExamSession_Proctor FOREIGN KEY (proctor_id)
        REFERENCES Proctor (proctor_id),
    CONSTRAINT CK_ExamSession_IdentityResult CHECK (identity_check_result IN
        ('Pending', 'Verified', 'Manual Review', 'Failed')),
    -- a session cannot end before it starts, and cannot end without starting
    CONSTRAINT CK_ExamSession_Times CHECK (
        end_time IS NULL OR (start_time IS NOT NULL AND end_time > start_time))
);
GO


-- ExamSessionAccomodation Table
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


-- ConsentRecord Table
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


-- TestingCenter Table
CREATE TABLE TestingCenter (
    center_id   INT IDENTITY(1,1)   PRIMARY KEY,
    name        NVARCHAR(100)       NOT NULL UNIQUE,
    location    NVARCHAR(150)       NOT NULL
);
GO


-- TestingCenterBooking Table
CREATE TABLE TestingCenterBooking (
    booking_id      INT IDENTITY(1,1)   PRIMARY KEY,
    student_id      INT                 NOT NULL FOREIGN KEY REFERENCES Student(student_id),
    exam_id         INT                 NOT NULL FOREIGN KEY REFERENCES Exam(exam_id),
    center_id       INT                 NOT NULL FOREIGN KEY REFERENCES TestingCenter(center_id),
    booking_time    DATETIME2(0)        NOT NULL DEFAULT SYSDATETIME(),
    booking_status  VARCHAR(15)         NOT NULL CHECK (booking_status IN ('Pending', 'Confirmed', 'Cancelled', 'Attended')),
    seat_number     VARCHAR(10)         NOT NULL,
    UNIQUE (center_id, exam_id, seat_number)
);
GO


-- SystemCheck Table
CREATE TABLE SystemCheck (
    check_id            INT IDENTITY(1,1)   PRIMARY KEY,
    session_id          INT                 NOT NULL FOREIGN KEY REFERENCES ExamSession(session_id),
    check_time          DATETIME2(0)        NOT NULL DEFAULT SYSDATETIME(),
    camera_status       VARCHAR(10)         NOT NULL CHECK (camera_status IN ('Pass', 'Fail', 'N/A')),
    microphone_status   VARCHAR(10)         NOT NULL CHECK (microphone_status IN ('Pass', 'Fail', 'N/A')),
    browser_status      VARCHAR(10)         NOT NULL CHECK (browser_status IN ('Pass', 'Fail')),
    network_status      VARCHAR(10)         NOT NULL CHECK (network_status IN ('Pass', 'Weak', 'Fail')),
    overall_result      VARCHAR(10)         NOT NULL CHECK (overall_result IN ('Pass', 'Warning', 'Fail'))
);
GO


-- IdentityVerification Table
CREATE TABLE IdentityVerification (
    verification_id     INT IDENTITY(1,1)   PRIMARY KEY,
    session_id          INT                 NOT NULL FOREIGN KEY REFERENCES ExamSession(session_id),
    proctor_id          INT                 NULL FOREIGN KEY REFERENCES Proctor(proctor_id),
    method              VARCHAR(15)         NOT NULL CHECK (method IN ('Automated', 'Manual')),
    verification_time   DATETIME2(0)        NOT NULL,
    outcome             VARCHAR(10)         NOT NULL CHECK (outcome IN ('Verified', 'Failed')),
    failure_reason      NVARCHAR(200)       NULL,
    CHECK (method = 'Manual' OR proctor_id IS NULL)
);
GO


-- Disconnection Table
CREATE TABLE Disconnection (
    disconnection_id    INT IDENTITY(1,1)   PRIMARY KEY,
    session_id          INT                 NOT NULL FOREIGN KEY REFERENCES ExamSession(session_id),
    instructor_id       INT                 NULL FOREIGN KEY REFERENCES Instructor(instructor_id),
    disconnect_time     DATETIME2(0)        NOT NULL,
    reconnect_time      DATETIME2(0)        NULL,
    CHECK (reconnect_time IS NULL OR reconnect_time > disconnect_time)
);
GO


-- Recording Table
CREATE TABLE Recording (
    recording_id        INT IDENTITY(1,1)   PRIMARY KEY,
    session_id          INT                 NOT NULL FOREIGN KEY REFERENCES ExamSession(session_id),
    recording_type      VARCHAR(15)         NOT NULL CHECK (recording_type IN ('Screen', 'Webcam', 'Audio', 'Room Scan')),
    file_reference      NVARCHAR(400)       NOT NULL UNIQUE,
    created_at          DATETIME2(0)        NOT NULL DEFAULT SYSDATETIME(),
    encryption_status   VARCHAR(15)         NOT NULL DEFAULT 'Encrypted',
    retention_status    VARCHAR(15)         NOT NULL CHECK (retention_status IN ('Retained', 'Scheduled', 'Deleted'))
);
GO


-- AIEvent Table
CREATE TABLE AIEvent (
    event_id        INT IDENTITY(1,1)   PRIMARY KEY,
    session_id      INT                 NOT NULL FOREIGN KEY REFERENCES ExamSession(session_id),
    recording_id    INT                 NOT NULL FOREIGN KEY REFERENCES Recording(recording_id),
    event_type      VARCHAR(30)         NOT NULL CHECK (event_type IN ('Second Face', 'Left Camera View', 'Phone Detected', 'Other Window', 'Voice Detected')),
    event_time      DATETIME2(0)        NOT NULL,
    severity_score  DECIMAL(4,2)        NOT NULL CHECK (severity_score BETWEEN 0 AND 10)
);
GO


-- ProctorAction Table
CREATE TABLE ProctorAction (
    action_id       INT IDENTITY(1,1)   PRIMARY KEY,
    event_id        INT                 NOT NULL FOREIGN KEY REFERENCES AIEvent(event_id),
    proctor_id      INT                 NOT NULL FOREIGN KEY REFERENCES Proctor(proctor_id),
    action_type     VARCHAR(20)         NOT NULL CHECK (action_type IN ('Warning', 'Observation', 'Escalation')),
    action_time     DATETIME2(0)        NOT NULL,
    warning_text    NVARCHAR(300)       NULL
);
GO


-- Reviewer Table
CREATE TABLE Reviewer (
    reviewer_id     INT IDENTITY(1,1)   PRIMARY KEY,
    name            NVARCHAR(100)       NOT NULL
);
GO


-- Review Table
CREATE TABLE Review (
    review_id       INT IDENTITY(1,1)   PRIMARY KEY,
    event_id        INT                 NOT NULL UNIQUE FOREIGN KEY REFERENCES AIEvent(event_id),
    reviewer_id     INT                 NOT NULL FOREIGN KEY REFERENCES Reviewer(reviewer_id),
    review_time     DATETIME2(0)        NOT NULL,
    decision        VARCHAR(25)         NOT NULL CHECK (decision IN ('No Issue', 'Minor Issue', 'Suspected Misconduct')),
    review_notes    NVARCHAR(1000)      NULL
);
GO


-- AcademicIntegrityCommittee Table
CREATE TABLE AcademicIntegrityCommittee (
    committee_id    INT IDENTITY(1,1)   PRIMARY KEY,
    name            NVARCHAR(100)       NOT NULL UNIQUE
);
GO


-- IntegrityCase Table
CREATE TABLE IntegrityCase (
    case_id                 INT IDENTITY(1,1)   PRIMARY KEY,
    student_id              INT                 NOT NULL FOREIGN KEY REFERENCES Student(student_id),
    exam_id                 INT                 NOT NULL FOREIGN KEY REFERENCES Exam(exam_id),
    review_id               INT                 NOT NULL FOREIGN KEY REFERENCES Review(review_id),
    committee_id            INT                 NOT NULL FOREIGN KEY REFERENCES AcademicIntegrityCommittee(committee_id),
    case_status             VARCHAR(20)         NOT NULL DEFAULT 'Open' CHECK (case_status IN ('Open', 'Awaiting Response', 'Under Review', 'Decided', 'Closed')),
    opened_date             DATETIME2(0)        NOT NULL DEFAULT SYSDATETIME(),
    response_due_date       DATETIME2(0)        NOT NULL,
    recording_deletion_date DATETIME2(0)        NULL,
    CHECK (response_due_date >= opened_date)
);
GO


-- StudentResponse Table
CREATE TABLE StudentResponse (
    response_id     INT IDENTITY(1,1)   PRIMARY KEY,
    case_id         INT                 NOT NULL UNIQUE FOREIGN KEY REFERENCES IntegrityCase(case_id),
    response_text   NVARCHAR(MAX)       NOT NULL,
    submitted_at    DATETIME2(0)        NOT NULL DEFAULT SYSDATETIME()
);
GO


-- Appeal Table
CREATE TABLE Appeal (
    appeal_id       INT IDENTITY(1,1)   PRIMARY KEY,
    case_id         INT                 NOT NULL UNIQUE FOREIGN KEY REFERENCES IntegrityCase(case_id),
    appeal_date     DATETIME2(0)        NOT NULL,
    appeal_reason   NVARCHAR(1000)      NOT NULL,
    appeal_outcome  VARCHAR(15)         NOT NULL DEFAULT 'Pending' CHECK (appeal_outcome IN ('Pending', 'Upheld', 'Rejected'))
);
GO


-- CaseNotification Table
CREATE TABLE CaseNotification (
    notification_id INT IDENTITY(1,1)   PRIMARY KEY,
    case_id         INT                 NOT NULL FOREIGN KEY REFERENCES IntegrityCase(case_id),
    channel         VARCHAR(10)         NOT NULL CHECK (channel IN ('Email', 'Portal', 'SMS')),
    sent_at         DATETIME2(0)        NOT NULL,
    delivery_status VARCHAR(10)         NOT NULL CHECK (delivery_status IN ('Sent', 'Delivered', 'Failed'))
);
GO


-- CommitteeDecision Table
CREATE TABLE CommitteeDecision (
    decision_id         INT IDENTITY(1,1)   PRIMARY KEY,
    case_id             INT                 NOT NULL UNIQUE FOREIGN KEY REFERENCES IntegrityCase(case_id),
    decision_date       DATETIME2(0)        NOT NULL,
    decision_outcome    VARCHAR(25)         NOT NULL CHECK (decision_outcome IN ('No Violation', 'Violation - Warning', 'Violation - Grade Penalty', 'Referred'))
);
GO


PRINT 'All of the database tables are created successfully.';
GO