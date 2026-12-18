/* ============================================================================
   MERSAD: AI-Assisted Exam Proctoring with Human Review
   Script: 02_Monitoring_Sample_Data.sql
   Owner:  Member 2 - Monitoring & Technical
   Target: Microsoft SQL Server (T-SQL)

   Prerequisites:
     1. 00_Create_Database.sql, 01_Create_Core_Tables.sql,
        02_Create_Monitoring_Tables.sql, 03_Create_Integrity_Tables.sql,
        and 04_Create_ExamAllowedMaterial.sql have been executed.
     2. 01_Core_Sample_Data.sql (Member 1) has populated Student 1..15,
        Instructor 1..6, Exam 1..10, and ExamSession 1..24.

   Notes:
     - Parent rows are inserted before child rows.
     - Covers varied SystemCheck results (Pass/Warning/Fail), sessions with
       and without disconnections, >10 min outage with instructor retake review,
       bookings across centers/statuses/dates (including upcoming finals 3, 5, 7),
       automated & manual identity verification, external recording URIs, and
       7 AI monitoring events aligned with Member 3's 03_Integrity_Sample_Data.sql.
   ============================================================================ */

USE MERSAD_DB;
GO

SET NOCOUNT ON;
SET XACT_ABORT ON;
GO

BEGIN TRANSACTION;

-- Resolve Member 1 parent IDs dynamically (aligned with 01_Core_Sample_Data.sql)
DECLARE
    @instructor1 INT = (SELECT TOP (1) instructor_id FROM dbo.Instructor ORDER BY instructor_id),
    @instructor3 INT = (SELECT TOP (1) instructor_id FROM dbo.Instructor WHERE instructor_id = 3),
    @exam1       INT = (SELECT TOP (1) exam_id FROM dbo.Exam WHERE exam_id = 1),
    @exam3       INT = (SELECT TOP (1) exam_id FROM dbo.Exam WHERE exam_id = 3),
    @exam5       INT = (SELECT TOP (1) exam_id FROM dbo.Exam WHERE exam_id = 5),
    @exam7       INT = (SELECT TOP (1) exam_id FROM dbo.Exam WHERE exam_id = 7),
    @student1    INT = (SELECT TOP (1) student_id FROM dbo.Student WHERE student_id = 1),
    @student2    INT = (SELECT TOP (1) student_id FROM dbo.Student WHERE student_id = 2),
    @student3    INT = (SELECT TOP (1) student_id FROM dbo.Student WHERE student_id = 3),
    @student4    INT = (SELECT TOP (1) student_id FROM dbo.Student WHERE student_id = 4),
    @student7    INT = (SELECT TOP (1) student_id FROM dbo.Student WHERE student_id = 7),
    @student8    INT = (SELECT TOP (1) student_id FROM dbo.Student WHERE student_id = 8),
    @student11   INT = (SELECT TOP (1) student_id FROM dbo.Student WHERE student_id = 11),
    @session1    INT = (SELECT TOP (1) session_id FROM dbo.ExamSession WHERE session_id = 1),
    @session2    INT = (SELECT TOP (1) session_id FROM dbo.ExamSession WHERE session_id = 2),
    @session3    INT = (SELECT TOP (1) session_id FROM dbo.ExamSession WHERE session_id = 3),
    @session4    INT = (SELECT TOP (1) session_id FROM dbo.ExamSession WHERE session_id = 4),
    @session7    INT = (SELECT TOP (1) session_id FROM dbo.ExamSession WHERE session_id = 7),
    @session10   INT = (SELECT TOP (1) session_id FROM dbo.ExamSession WHERE session_id = 10),
    @session13   INT = (SELECT TOP (1) session_id FROM dbo.ExamSession WHERE session_id = 13),
    @session17   INT = (SELECT TOP (1) session_id FROM dbo.ExamSession WHERE session_id = 17);

-- Fallbacks if run against a minimal core dataset
IF @exam1 IS NULL SELECT TOP (1) @exam1 = exam_id FROM dbo.Exam ORDER BY exam_id;
SET @exam3 = COALESCE(@exam3, @exam1);
SET @exam5 = COALESCE(@exam5, @exam1);
SET @exam7 = COALESCE(@exam7, @exam3, @exam1);
SET @instructor3 = COALESCE(@instructor3, @instructor1);

IF @student1 IS NULL SELECT TOP (1) @student1 = student_id FROM dbo.Student ORDER BY student_id;
SET @student2  = COALESCE(@student2, @student1);
SET @student3  = COALESCE(@student3, @student2, @student1);
SET @student4  = COALESCE(@student4, @student1);
SET @student7  = COALESCE(@student7, @student2);
SET @student8  = COALESCE(@student8, @student3);
SET @student11 = COALESCE(@student11, @student1);

IF @session1 IS NULL SELECT TOP (1) @session1 = session_id FROM dbo.ExamSession ORDER BY session_id;
SET @session2  = COALESCE(@session2, @session1);
SET @session3  = COALESCE(@session3, @session2, @session1);
SET @session4  = COALESCE(@session4, @session3, @session2, @session1);
SET @session7  = COALESCE(@session7, @session2);
SET @session10 = COALESCE(@session10, @session3);
SET @session13 = COALESCE(@session13, @session4);
SET @session17 = COALESCE(@session17, @session4);

IF @instructor1 IS NULL OR @exam1 IS NULL OR @student1 IS NULL OR @session1 IS NULL
BEGIN
    ROLLBACK TRANSACTION;
    THROW 50002, 'Member 1 core tables must contain sample data (Instructor, Exam, Student, ExamSession) before running 02_Monitoring_Sample_Data.sql.', 1;
END;

/* ----------------------------------------------------------------------------
   1. TestingCenter (Parent table)
   ---------------------------------------------------------------------------- */
DECLARE @center1 INT, @center2 INT, @center3 INT;

INSERT INTO dbo.TestingCenter (name, location)
VALUES (N'NIU Main Campus Lab A', N'Building 3, Floor 2, Room 204');
SET @center1 = SCOPE_IDENTITY();

INSERT INTO dbo.TestingCenter (name, location)
VALUES (N'NIU Engineering Annex Center', N'Engineering Wing, Ground Floor, Hall B');
SET @center2 = SCOPE_IDENTITY();

INSERT INTO dbo.TestingCenter (name, location)
VALUES (N'Alexandria Partner Testing Hub', N'Smouha Academic Complex, Suite 12');
SET @center3 = SCOPE_IDENTITY();

/* ----------------------------------------------------------------------------
   2. Proctor (Parent table)
   ---------------------------------------------------------------------------- */
DECLARE @proctor1 INT, @proctor2 INT, @proctor3 INT;

INSERT INTO dbo.Proctor (name) VALUES (N'Nadia El-Masry');
SET @proctor1 = SCOPE_IDENTITY();

INSERT INTO dbo.Proctor (name) VALUES (N'Karim Mansour');
SET @proctor2 = SCOPE_IDENTITY();

INSERT INTO dbo.Proctor (name) VALUES (N'Salma Abdelrahman');
SET @proctor3 = SCOPE_IDENTITY();

-- Assign proctors to completed/in-progress ExamSession rows (leave upcoming 22-24 NULL)
UPDATE dbo.ExamSession SET proctor_id = @proctor1 WHERE session_id IN (@session1, @session2, @session3, @session4) AND proctor_id IS NULL;
UPDATE dbo.ExamSession SET proctor_id = @proctor2 WHERE session_id IN (@session7, @session10) AND proctor_id IS NULL;
UPDATE dbo.ExamSession SET proctor_id = @proctor3 WHERE session_id IN (@session13, @session17) AND proctor_id IS NULL;

/* ----------------------------------------------------------------------------
   3. TestingCenterBooking (Child of Student, Exam, TestingCenter)
   Covers Pending, Confirmed, Cancelled, Attended across multiple centers & dates.
   ---------------------------------------------------------------------------- */
INSERT INTO dbo.TestingCenterBooking (student_id, exam_id, center_id, booking_time, booking_status, seat_number)
VALUES
    (@student1,  @exam1, @center1, '2026-11-02 09:15:00', 'Attended',  'A-01'),
    (@student2,  @exam1, @center1, '2026-11-02 10:30:00', 'Attended',  'A-02'),
    (@student3,  @exam3, @center2, '2026-12-14 14:00:00', 'Confirmed', 'B-05'),
    (@student4,  @exam3, @center1, '2026-12-14 15:10:00', 'Confirmed', 'A-04'),
    (@student7,  @exam5, @center2, '2026-12-15 08:45:00', 'Pending',   'B-12'),
    (@student8,  @exam5, @center3, '2026-12-16 11:20:00', 'Cancelled', 'C-03'),
    (@student11, @exam7, @center1, '2026-12-17 16:05:00', 'Confirmed', 'A-10'),
    (@student1,  @exam7, @center3, '2026-12-17 17:30:00', 'Pending',   'C-08');

/* ----------------------------------------------------------------------------
   4. SystemCheck (Child of ExamSession)
   Covers Pass, Warning, and Fail overall_result categories (used by Q01 & Q05).
   ---------------------------------------------------------------------------- */
INSERT INTO dbo.SystemCheck (session_id, check_time, camera_status, microphone_status, browser_status, network_status, overall_result)
VALUES
    (@session1,  '2026-11-05 09:45:00', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
    (@session2,  '2026-11-05 09:47:00', 'Pass', 'Pass', 'Pass', 'Weak', 'Warning'),
    (@session3,  '2026-11-05 09:50:00', 'Fail', 'Pass', 'Pass', 'Pass', 'Fail'),
    (@session3,  '2026-11-05 09:55:00', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
    (@session4,  '2026-11-05 09:48:00', 'N/A',  'N/A',  'Pass', 'Weak', 'Warning'),
    (@session10, '2026-11-28 09:52:00', 'Pass', 'Fail', 'Fail', 'Fail', 'Fail'),
    (@session13, '2026-12-08 10:50:00', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass');

/* ----------------------------------------------------------------------------
   5. IdentityVerification (Child of ExamSession, optional Proctor)
   Covers Automated (proctor_id IS NULL) and Manual (proctor_id NOT NULL).
   ---------------------------------------------------------------------------- */
INSERT INTO dbo.IdentityVerification (session_id, proctor_id, method, verification_time, outcome, failure_reason)
VALUES
    (@session1,  NULL,      'Automated', '2026-11-05 09:56:00', 'Verified', NULL),
    (@session2,  NULL,      'Automated', '2026-11-05 09:57:00', 'Failed',   N'Low webcam lighting prevented face match'),
    (@session2,  @proctor1, 'Manual',    '2026-11-05 09:59:00', 'Verified', NULL),
    (@session3,  @proctor1, 'Manual',    '2026-11-05 10:01:00', 'Verified', NULL),
    (@session10, NULL,      'Automated', '2026-11-28 10:02:00', 'Failed',   N'Student ID card glare detected');

/* ----------------------------------------------------------------------------
   6. Disconnection (Child of ExamSession, optional Instructor)
   Note: Most sessions intentionally have no Disconnection rows so Q02
         (LEFT JOIN) and Q04 (NOT EXISTS) clearly show 0-disconnection sessions.
   ---------------------------------------------------------------------------- */
INSERT INTO dbo.Disconnection (session_id, instructor_id, disconnect_time, reconnect_time)
VALUES
    -- Short disconnection (4 min): no instructor retake decision needed
    (@session1,  NULL,         '2026-11-05 10:20:00', '2026-11-05 10:24:00'),
    -- Long disconnection (16 min > 10 min): instructor reviewed retake eligibility
    (@session2,  @instructor1, '2026-11-05 10:30:00', '2026-11-05 10:46:00'),
    -- Second short disconnection in same session (3 min)
    (@session2,  NULL,         '2026-11-05 10:52:00', '2026-11-05 10:55:00'),
    -- Outage > 10 min on session 13
    (@session13, @instructor3, '2026-12-08 11:15:00', '2026-12-08 11:29:00');

/* ----------------------------------------------------------------------------
   7. Recording (Child of ExamSession)
   Stores external encrypted URIs only, never binary BLOBs.
   ---------------------------------------------------------------------------- */
DECLARE @rec1 INT, @rec2 INT, @rec3 INT, @rec4 INT, @rec5 INT, @rec6 INT, @rec7 INT;

INSERT INTO dbo.Recording (session_id, recording_type, file_reference, created_at, encryption_status, retention_status)
VALUES (@session3, 'Webcam', N's3://mersad-recordings-niu/2026/fall/ses3_webcam.enc', '2026-11-05 10:04:00', 'Encrypted', 'Retained');
SET @rec1 = SCOPE_IDENTITY();

INSERT INTO dbo.Recording (session_id, recording_type, file_reference, created_at, encryption_status, retention_status)
VALUES (@session2, 'Webcam', N's3://mersad-recordings-niu/2026/fall/ses2_webcam.enc', '2026-11-05 10:00:00', 'Encrypted', 'Scheduled');
SET @rec2 = SCOPE_IDENTITY();

INSERT INTO dbo.Recording (session_id, recording_type, file_reference, created_at, encryption_status, retention_status)
VALUES (@session10, 'Webcam', N's3://mersad-recordings-niu/2026/fall/ses10_webcam.enc', '2026-11-28 10:06:00', 'Encrypted', 'Retained');
SET @rec3 = SCOPE_IDENTITY();

INSERT INTO dbo.Recording (session_id, recording_type, file_reference, created_at, encryption_status, retention_status)
VALUES (@session13, 'Screen', N's3://mersad-recordings-niu/2026/fall/ses13_screen.enc', '2026-12-08 11:02:00', 'Encrypted', 'Retained');
SET @rec4 = SCOPE_IDENTITY();

INSERT INTO dbo.Recording (session_id, recording_type, file_reference, created_at, encryption_status, retention_status)
VALUES (@session7, 'Audio', N's3://mersad-recordings-niu/2026/fall/ses7_audio.enc', '2026-12-03 10:03:00', 'Encrypted', 'Retained');
SET @rec5 = SCOPE_IDENTITY();

INSERT INTO dbo.Recording (session_id, recording_type, file_reference, created_at, encryption_status, retention_status)
VALUES (@session17, 'Room Scan', N's3://mersad-recordings-niu/2026/fall/ses17_room.enc', '2026-12-10 12:01:00', 'Encrypted', 'Retained');
SET @rec6 = SCOPE_IDENTITY();

INSERT INTO dbo.Recording (session_id, recording_type, file_reference, created_at, encryption_status, retention_status)
VALUES (@session1, 'Screen', N's3://mersad-recordings-niu/2026/fall/ses1_screen.enc', '2026-11-05 10:01:00', 'Encrypted', 'Deleted');
SET @rec7 = SCOPE_IDENTITY();

/* ----------------------------------------------------------------------------
   8. AIEvent (Child of ExamSession and Recording)
   Evidence/flag records only; never represent final misconduct decisions.
   7 events align 1:1 with Member 3's ProctorAction and Review sample rows.
   ---------------------------------------------------------------------------- */
INSERT INTO dbo.AIEvent (session_id, recording_id, event_type, event_time, severity_score)
VALUES
    (@session3,  @rec1, 'Second Face',      '2026-11-05 10:22:00', 8.90),
    (@session2,  @rec2, 'Left Camera View', '2026-11-05 10:38:00', 3.20),
    (@session10, @rec3, 'Phone Detected',   '2026-11-28 10:12:00', 9.10),
    (@session13, @rec4, 'Other Window',     '2026-12-08 11:18:00', 4.50),
    (@session7,  @rec5, 'Voice Detected',   '2026-12-03 10:16:00', 7.80),
    (@session17, @rec6, 'Left Camera View', '2026-12-10 12:40:00', 8.10),
    (@session1,  @rec7, 'Other Window',     '2026-11-05 10:42:00', 6.40);

COMMIT TRANSACTION;
GO
