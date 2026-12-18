/* ============================================================================
   MERSAD: AI-Assisted Exam Proctoring with Human Review
   Script: 02_Create_Monitoring_Tables.sql
   Owner:  Member 2 - Monitoring & Technical
   Target: Microsoft SQL Server (T-SQL)

   Build Order Dependency:
     1. 00_Create_Database.sql         (Member 1)
     2. 01_Create_Core_Tables.sql      (Member 1 - creates Student, Exam,
                                        Instructor, ExamSession, etc.)
     3. 02_Create_Monitoring_Tables.sql (This script - creates Member 2's 8
                                        tables and adds FK_ExamSession_Proctor)
     4. 03_Create_Integrity_Tables.sql (Member 3)
     5. 04_Create_ExamAllowedMaterial.sql (Member 1)

   Notes:
     - Select/USE the target database created in 00_Create_Database.sql before
       executing this script (or uncomment USE [MERSAD_DB]; with Member 1's DB name).
     - Derived attribute Disconnection.duration_minutes is NOT stored; compute
       it dynamically via DATEDIFF(MINUTE, disconnect_time, reconnect_time).
     - Recording.file_reference stores external file paths/URIs only (no BLOBs).
     - AIEvent rows represent monitoring flags/evidence only, never misconduct
       decisions.
   ============================================================================ */

USE MERSAD_DB;
GO

SET ANSI_NULLS ON;
SET QUOTED_IDENTIFIER ON;
SET NOEXEC OFF;
GO

-- Ensure Member 1 prerequisite tables exist before creating dependent tables
IF OBJECT_ID(N'dbo.Student', N'U') IS NULL
   OR OBJECT_ID(N'dbo.Exam', N'U') IS NULL
   OR OBJECT_ID(N'dbo.Instructor', N'U') IS NULL
   OR OBJECT_ID(N'dbo.ExamSession', N'U') IS NULL
BEGIN
    RAISERROR('Prerequisite Member 1 core tables (Student, Exam, Instructor, ExamSession) must exist before running 02_Create_Monitoring_Tables.sql.', 16, 1);
    SET NOEXEC ON;
END;
GO

/* ----------------------------------------------------------------------------
   1. TestingCenter
   Campus testing centers for students needing an alternative venue.
   ---------------------------------------------------------------------------- */
CREATE TABLE dbo.TestingCenter (
    center_id INT IDENTITY(1,1) NOT NULL,
    name      NVARCHAR(100)     NOT NULL,
    location  NVARCHAR(150)     NOT NULL,

    CONSTRAINT PK_TestingCenter PRIMARY KEY CLUSTERED (center_id),
    CONSTRAINT UQ_TestingCenter_Name UNIQUE (name),
    CONSTRAINT CK_TestingCenter_Name_NotBlank CHECK (LEN(LTRIM(RTRIM(name))) > 0),
    CONSTRAINT CK_TestingCenter_Location_NotBlank CHECK (LEN(LTRIM(RTRIM(location))) > 0)
);
GO

/* ----------------------------------------------------------------------------
   2. TestingCenterBooking
   Seat bookings at campus testing centers (Books, For_Exam, At_Center).
   ---------------------------------------------------------------------------- */
CREATE TABLE dbo.TestingCenterBooking (
    booking_id     INT IDENTITY(1,1) NOT NULL,
    student_id     INT               NOT NULL,
    exam_id        INT               NOT NULL,
    center_id      INT               NOT NULL,
    booking_time   DATETIME2(0)      NOT NULL
        CONSTRAINT DF_TestingCenterBooking_BookingTime DEFAULT SYSDATETIME(),
    booking_status VARCHAR(15)       NOT NULL,
    seat_number    VARCHAR(10)       NOT NULL,

    CONSTRAINT PK_TestingCenterBooking PRIMARY KEY CLUSTERED (booking_id),
    CONSTRAINT FK_TestingCenterBooking_Student
        FOREIGN KEY (student_id) REFERENCES dbo.Student(student_id),
    CONSTRAINT FK_TestingCenterBooking_Exam
        FOREIGN KEY (exam_id) REFERENCES dbo.Exam(exam_id),
    CONSTRAINT FK_TestingCenterBooking_TestingCenter
        FOREIGN KEY (center_id) REFERENCES dbo.TestingCenter(center_id),
    CONSTRAINT CK_TestingCenterBooking_Status
        CHECK (booking_status IN ('Pending', 'Confirmed', 'Cancelled', 'Attended')),
    CONSTRAINT CK_TestingCenterBooking_Seat_NotBlank
        CHECK (LEN(LTRIM(RTRIM(seat_number))) > 0),
    CONSTRAINT UQ_TestingCenterBooking_CenterExamSeat
        UNIQUE (center_id, exam_id, seat_number)
);
GO

/* ----------------------------------------------------------------------------
   3. SystemCheck
   Pre-exam device/network readiness checks for an ExamSession (Runs_Check).
   ---------------------------------------------------------------------------- */
CREATE TABLE dbo.SystemCheck (
    check_id          INT IDENTITY(1,1) NOT NULL,
    session_id        INT               NOT NULL,
    check_time        DATETIME2(0)      NOT NULL
        CONSTRAINT DF_SystemCheck_CheckTime DEFAULT SYSDATETIME(),
    camera_status     VARCHAR(10)       NOT NULL,
    microphone_status VARCHAR(10)       NOT NULL,
    browser_status    VARCHAR(10)       NOT NULL,
    network_status    VARCHAR(10)       NOT NULL,
    overall_result    VARCHAR(10)       NOT NULL,

    CONSTRAINT PK_SystemCheck PRIMARY KEY CLUSTERED (check_id),
    CONSTRAINT FK_SystemCheck_ExamSession
        FOREIGN KEY (session_id) REFERENCES dbo.ExamSession(session_id),
    CONSTRAINT CK_SystemCheck_CameraStatus
        CHECK (camera_status IN ('Pass', 'Fail', 'N/A')),
    CONSTRAINT CK_SystemCheck_MicrophoneStatus
        CHECK (microphone_status IN ('Pass', 'Fail', 'N/A')),
    CONSTRAINT CK_SystemCheck_BrowserStatus
        CHECK (browser_status IN ('Pass', 'Fail')),
    CONSTRAINT CK_SystemCheck_NetworkStatus
        CHECK (network_status IN ('Pass', 'Weak', 'Fail')),
    CONSTRAINT CK_SystemCheck_OverallResult
        CHECK (overall_result IN ('Pass', 'Warning', 'Fail'))
);
GO

/* ----------------------------------------------------------------------------
   4. Proctor
   Live proctors supervising exam sessions and performing manual verification.
   ---------------------------------------------------------------------------- */
CREATE TABLE dbo.Proctor (
    proctor_id INT IDENTITY(1,1) NOT NULL,
    name       NVARCHAR(100)     NOT NULL,

    CONSTRAINT PK_Proctor PRIMARY KEY CLUSTERED (proctor_id),
    CONSTRAINT CK_Proctor_Name_NotBlank CHECK (LEN(LTRIM(RTRIM(name))) > 0)
);
GO

/* ----------------------------------------------------------------------------
   5. IdentityVerification
   Identity check attempts (Has_Verification, Manually_Verifies).
   Business rule: Automated checks must leave proctor_id NULL
                  (method = 'Manual' OR proctor_id IS NULL).
   ---------------------------------------------------------------------------- */
CREATE TABLE dbo.IdentityVerification (
    verification_id   INT IDENTITY(1,1) NOT NULL,
    session_id        INT               NOT NULL,
    proctor_id        INT               NULL,
    method            VARCHAR(15)       NOT NULL,
    verification_time DATETIME2(0)      NOT NULL,
    outcome           VARCHAR(10)       NOT NULL,
    failure_reason    NVARCHAR(200)     NULL,

    CONSTRAINT PK_IdentityVerification PRIMARY KEY CLUSTERED (verification_id),
    CONSTRAINT FK_IdentityVerification_ExamSession
        FOREIGN KEY (session_id) REFERENCES dbo.ExamSession(session_id),
    CONSTRAINT FK_IdentityVerification_Proctor
        FOREIGN KEY (proctor_id) REFERENCES dbo.Proctor(proctor_id),
    CONSTRAINT CK_IdentityVerification_Method
        CHECK (method IN ('Automated', 'Manual')),
    CONSTRAINT CK_IdentityVerification_Outcome
        CHECK (outcome IN ('Verified', 'Failed')),
    CONSTRAINT CK_IdentityVerification_ManualProctor
        CHECK (method = 'Manual' OR proctor_id IS NULL)
);
GO

/* ----------------------------------------------------------------------------
   6. Disconnection
   Connectivity interruptions logged separately from AI flags
   (Experiences, Decides_Retake).
   duration_minutes is derived via DATEDIFF(MINUTE, disconnect_time, reconnect_time).
   ---------------------------------------------------------------------------- */
CREATE TABLE dbo.Disconnection (
    disconnection_id INT IDENTITY(1,1) NOT NULL,
    session_id       INT               NOT NULL,
    instructor_id    INT               NULL,
    disconnect_time  DATETIME2(0)      NOT NULL,
    reconnect_time   DATETIME2(0)      NULL,

    CONSTRAINT PK_Disconnection PRIMARY KEY CLUSTERED (disconnection_id),
    CONSTRAINT FK_Disconnection_ExamSession
        FOREIGN KEY (session_id) REFERENCES dbo.ExamSession(session_id),
    CONSTRAINT FK_Disconnection_Instructor
        FOREIGN KEY (instructor_id) REFERENCES dbo.Instructor(instructor_id),
    CONSTRAINT CK_Disconnection_ReconnectAfterDisconnect
        CHECK (reconnect_time IS NULL OR reconnect_time > disconnect_time)
);
GO

/* ----------------------------------------------------------------------------
   7. Recording
   Encrypted session recordings stored externally (Produces).
   ---------------------------------------------------------------------------- */
CREATE TABLE dbo.Recording (
    recording_id      INT IDENTITY(1,1) NOT NULL,
    session_id        INT               NOT NULL,
    recording_type    VARCHAR(15)       NOT NULL,
    file_reference    NVARCHAR(400)     NOT NULL,
    created_at        DATETIME2(0)      NOT NULL
        CONSTRAINT DF_Recording_CreatedAt DEFAULT SYSDATETIME(),
    encryption_status VARCHAR(15)       NOT NULL
        CONSTRAINT DF_Recording_EncryptionStatus DEFAULT 'Encrypted',
    retention_status  VARCHAR(15)       NOT NULL,

    CONSTRAINT PK_Recording PRIMARY KEY CLUSTERED (recording_id),
    CONSTRAINT FK_Recording_ExamSession
        FOREIGN KEY (session_id) REFERENCES dbo.ExamSession(session_id),
    CONSTRAINT UQ_Recording_FileReference UNIQUE (file_reference),
    CONSTRAINT CK_Recording_FileReference_NotBlank
        CHECK (LEN(LTRIM(RTRIM(file_reference))) > 0),
    CONSTRAINT CK_Recording_Type
        CHECK (recording_type IN ('Screen', 'Webcam', 'Audio', 'Room Scan')),
    CONSTRAINT CK_Recording_RetentionStatus
        CHECK (retention_status IN ('Retained', 'Scheduled', 'Deleted'))
);
GO

/* ----------------------------------------------------------------------------
   8. AIEvent
   AI-generated monitoring flags (Generates, Evidence_For).
   Evidence only: AI flags never stop exams or decide academic misconduct.
   ---------------------------------------------------------------------------- */
CREATE TABLE dbo.AIEvent (
    event_id       INT IDENTITY(1,1) NOT NULL,
    session_id     INT               NOT NULL,
    recording_id   INT               NOT NULL,
    event_type     VARCHAR(30)       NOT NULL,
    event_time     DATETIME2(0)      NOT NULL,
    severity_score DECIMAL(4,2)      NOT NULL,

    CONSTRAINT PK_AIEvent PRIMARY KEY CLUSTERED (event_id),
    CONSTRAINT FK_AIEvent_ExamSession
        FOREIGN KEY (session_id) REFERENCES dbo.ExamSession(session_id),
    CONSTRAINT FK_AIEvent_Recording
        FOREIGN KEY (recording_id) REFERENCES dbo.Recording(recording_id),
    CONSTRAINT CK_AIEvent_EventType
        CHECK (event_type IN (
            'Second Face',
            'Left Camera View',
            'Phone Detected',
            'Other Window',
            'Voice Detected'
        )),
    CONSTRAINT CK_AIEvent_SeverityScore
        CHECK (severity_score >= 0 AND severity_score <= 10)
);
GO

/* ----------------------------------------------------------------------------
   9. Cross-Module Foreign Key: ExamSession.proctor_id -> Proctor.proctor_id
   Added at the end of 02_Create_Monitoring_Tables.sql because Proctor is
   created after Member 1's ExamSession table.
   ---------------------------------------------------------------------------- */
IF NOT EXISTS (
    SELECT 1
    FROM sys.foreign_keys
    WHERE name = N'FK_ExamSession_Proctor'
      AND parent_object_id = OBJECT_ID(N'dbo.ExamSession')
)
BEGIN
    ALTER TABLE dbo.ExamSession
        ADD CONSTRAINT FK_ExamSession_Proctor
        FOREIGN KEY (proctor_id) REFERENCES dbo.Proctor(proctor_id);
END;
GO

SET NOEXEC OFF;
GO
