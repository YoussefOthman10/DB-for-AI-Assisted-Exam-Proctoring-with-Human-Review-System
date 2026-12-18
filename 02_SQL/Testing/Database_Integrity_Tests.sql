/* =====================================================================
   MERSAD - Database_Integrity_Tests.sql          Coordinator: Member 1
   Each test tries an operation and prints PASS/FAIL.
   Tests that must be REJECTED run inside a transaction that is always
   rolled back, so this script never changes the data.
   Sections:  [M1] Member 1 core tables  |  [M2] / [M3] appended by owners
   ===================================================================== */

USE MERSAD_DB;
GO
SET NOCOUNT ON;
GO

/* helper pattern used below:
   BEGIN TRY BEGIN TRAN; <bad statement>; ROLLBACK; PRINT 'FAIL ...' END TRY
   BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK; PRINT 'PASS ... (' + error message + ')' END CATCH */

PRINT '===== [M1] Core tables =====';

-- T01 PK uniqueness: duplicate Course.course_id
BEGIN TRY BEGIN TRAN;
    INSERT INTO Course (course_id, title) VALUES ('CDE312', N'Duplicate course');
    ROLLBACK; PRINT 'FAIL T01 duplicate Course PK was accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS T01 duplicate Course PK rejected (' + ERROR_MESSAGE() + ')'; END CATCH;

-- T02 PK uniqueness: duplicate ExamAllowedMaterial (exam_id, material_name)
BEGIN TRY BEGIN TRAN;
    INSERT INTO ExamAllowedMaterial (exam_id, material_name) VALUES (1, N'Basic calculator');
    ROLLBACK; PRINT 'FAIL T02 duplicate allowed material was accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS T02 duplicate allowed material rejected'; END CATCH;

-- T03 FK: Exam for a course that does not exist
BEGIN TRY BEGIN TRAN;
    INSERT INTO Exam (course_id, instructor_id, exam_date, duration_minutes, proctoring_level, grade_weight_percent)
    VALUES ('XXX999', 1, '2026-12-30 10:00', 60, 2, 20);
    ROLLBACK; PRINT 'FAIL T03 Exam with unknown course accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS T03 Exam with unknown course rejected'; END CATCH;

-- T04 FK: ExamSession for a student that does not exist
BEGIN TRY BEGIN TRAN;
    INSERT INTO ExamSession (student_id, exam_id) VALUES (99999, 1);
    ROLLBACK; PRINT 'FAIL T04 session for unknown student accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS T04 session for unknown student rejected'; END CATCH;

-- T05 FK on delete: an Exam that still has sessions cannot be deleted
BEGIN TRY BEGIN TRAN;
    DELETE FROM Exam WHERE exam_id = 1;
    ROLLBACK; PRINT 'FAIL T05 referenced Exam was deleted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS T05 referenced Exam delete rejected'; END CATCH;

-- T06 NOT NULL: Student.name
BEGIN TRY BEGIN TRAN;
    INSERT INTO Student (name, photo) VALUES (NULL, NULL);
    ROLLBACK; PRINT 'FAIL T06 NULL student name accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS T06 NULL student name rejected'; END CATCH;

-- T07 CHECK: BR-01 weight > 30% with proctoring level 1
BEGIN TRY BEGIN TRAN;
    INSERT INTO Exam (course_id, instructor_id, exam_date, duration_minutes, proctoring_level, grade_weight_percent)
    VALUES ('CDE312', 1, '2026-12-30 10:00', 60, 1, 40);
    ROLLBACK; PRINT 'FAIL T07 BR-01 violation accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS T07 BR-01 violation rejected (CK_Exam_BR01_LevelForWeight)'; END CATCH;

-- T08 CHECK: proctoring level outside 1-3
BEGIN TRY BEGIN TRAN;
    UPDATE Exam SET proctoring_level = 4 WHERE exam_id = 1;
    ROLLBACK; PRINT 'FAIL T08 proctoring level 4 accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS T08 proctoring level 4 rejected'; END CATCH;

-- T09 CHECK: session end_time before start_time
BEGIN TRY BEGIN TRAN;
    UPDATE ExamSession SET end_time = DATEADD(MINUTE, -5, start_time) WHERE session_id = 1;
    ROLLBACK; PRINT 'FAIL T09 end before start accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS T09 end before start rejected'; END CATCH;

-- T10 CHECK: accommodation approval_status domain
BEGIN TRY BEGIN TRAN;
    UPDATE Accommodation SET approval_status = 'Maybe' WHERE accommodation_id = 1;
    ROLLBACK; PRINT 'FAIL T10 invalid approval_status accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS T10 invalid approval_status rejected'; END CATCH;

-- T11 UNIQUE: same notice version twice for one session
BEGIN TRY BEGIN TRAN;
    INSERT INTO ConsentRecord (session_id, consent_status, notice_version, data_scope)
    VALUES (1, 'Given', 'v1.0', N'Screen + webcam recording');
    ROLLBACK; PRINT 'FAIL T11 duplicate consent notice accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS T11 duplicate consent notice rejected'; END CATCH;

-- T12 DEFAULT: consent_datetime, approval_status, identity_check_result filled automatically
BEGIN TRAN;
    DECLARE @sid INT, @cid INT, @aid INT;
    INSERT INTO ExamSession (student_id, exam_id) VALUES (2, 3);
    SET @sid = SCOPE_IDENTITY();
    INSERT INTO ConsentRecord (session_id, consent_status, notice_version, data_scope)
    VALUES (@sid, 'Given', 'v9.9', N'Test');
    SET @cid = SCOPE_IDENTITY();
    INSERT INTO Accommodation (student_id, accommodation_type) VALUES (2, 'Other');
    SET @aid = SCOPE_IDENTITY();
    IF (SELECT identity_check_result FROM ExamSession WHERE session_id = @sid) = 'Pending'
       AND (SELECT consent_datetime FROM ConsentRecord WHERE consent_id = @cid) IS NOT NULL
       AND (SELECT approval_status FROM Accommodation WHERE accommodation_id = @aid) = 'Pending'
        PRINT 'PASS T12 DEFAULT values applied';
    ELSE PRINT 'FAIL T12 DEFAULT values missing';
ROLLBACK;

-- T13 ExamAllowedMaterial linkage: deleting an exam removes its materials (ON DELETE CASCADE)
BEGIN TRAN;
    DECLARE @eid INT;
    INSERT INTO Exam (course_id, instructor_id, exam_date, duration_minutes, proctoring_level, grade_weight_percent)
    VALUES ('CNW241', 6, '2026-12-30 10:00', 30, 1, 5);
    SET @eid = SCOPE_IDENTITY();
    INSERT INTO ExamAllowedMaterial (exam_id, material_name) VALUES (@eid, N'A'), (@eid, N'B');
    DELETE FROM Exam WHERE exam_id = @eid;
    IF NOT EXISTS (SELECT 1 FROM ExamAllowedMaterial WHERE exam_id = @eid)
        PRINT 'PASS T13 materials deleted with their exam';
    ELSE PRINT 'FAIL T13 orphan materials remain';
ROLLBACK;

-- T14 Junction PK: same accommodation applied twice to one session
BEGIN TRY BEGIN TRAN;
    INSERT INTO ExamSessionAccommodation (session_id, accommodation_id) VALUES (4, 1);
    ROLLBACK; PRINT 'FAIL T14 duplicate Applies_To pair accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS T14 duplicate Applies_To pair rejected'; END CATCH;

-- T15 No orphan rows in Member 1 tables (should all be 0)
SELECT 'Orphan check (expect 0)' AS test,
  (SELECT COUNT(*) FROM Exam e WHERE NOT EXISTS (SELECT 1 FROM Course c WHERE c.course_id = e.course_id))
+ (SELECT COUNT(*) FROM ExamSession s WHERE NOT EXISTS (SELECT 1 FROM Student t WHERE t.student_id = s.student_id))
+ (SELECT COUNT(*) FROM ConsentRecord r WHERE NOT EXISTS (SELECT 1 FROM ExamSession s WHERE s.session_id = r.session_id))
  AS orphan_rows;
GO

PRINT '===== [M2] Monitoring tables (Member 2 constraint & FK checks) =====';
GO

-- Verify Disconnection.duration_minutes is derived (NOT stored physically)
SELECT
    CASE WHEN EXISTS (
        SELECT 1 FROM sys.columns
        WHERE object_id = OBJECT_ID(N'dbo.Disconnection')
          AND name = N'duration_minutes'
    )
    THEN 'FAIL: duration_minutes should be derived, not stored'
    ELSE 'PASS M2-00: Disconnection.duration_minutes is derived (not stored)'
    END AS DerivedAttributeCheck;
GO

-- M2-T01: UNIQUE TestingCenter.name
BEGIN TRY BEGIN TRAN;
    INSERT INTO dbo.TestingCenter (name, location)
    VALUES (N'NIU Main Campus Lab A', N'Duplicate Location');
    ROLLBACK; PRINT 'FAIL M2-T01 duplicate TestingCenter.name was accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS M2-T01 duplicate TestingCenter.name rejected'; END CATCH;

-- M2-T02: CHECK TestingCenterBooking.booking_status and UNIQUE(center_id, exam_id, seat_number)
BEGIN TRY BEGIN TRAN;
    DECLARE @s1 INT = (SELECT TOP 1 student_id FROM dbo.Student ORDER BY student_id);
    DECLARE @e1 INT = (SELECT TOP 1 exam_id FROM dbo.Exam ORDER BY exam_id);
    DECLARE @c1 INT = (SELECT TOP 1 center_id FROM dbo.TestingCenter ORDER BY center_id);
    INSERT INTO dbo.TestingCenterBooking (student_id, exam_id, center_id, booking_status, seat_number)
    VALUES (@s1, @e1, @c1, 'InvalidStatus', 'Z-99');
    ROLLBACK; PRINT 'FAIL M2-T02 invalid booking_status accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS M2-T02 invalid booking_status rejected'; END CATCH;

BEGIN TRY BEGIN TRAN;
    INSERT INTO dbo.TestingCenterBooking (student_id, exam_id, center_id, booking_status, seat_number)
    SELECT TOP 1 student_id, exam_id, center_id, 'Confirmed', seat_number
    FROM dbo.TestingCenterBooking;
    ROLLBACK; PRINT 'FAIL M2-T02b duplicate seat booking accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS M2-T02b duplicate (center_id, exam_id, seat_number) rejected'; END CATCH;

-- M2-T03: FK TestingCenterBooking -> Student
BEGIN TRY BEGIN TRAN;
    DECLARE @e2 INT = (SELECT TOP 1 exam_id FROM dbo.Exam ORDER BY exam_id);
    DECLARE @c2 INT = (SELECT TOP 1 center_id FROM dbo.TestingCenter ORDER BY center_id);
    INSERT INTO dbo.TestingCenterBooking (student_id, exam_id, center_id, booking_status, seat_number)
    VALUES (-99999, @e2, @c2, 'Pending', 'Z-98');
    ROLLBACK; PRINT 'FAIL M2-T03 nonexistent student_id FK accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS M2-T03 nonexistent student_id FK rejected'; END CATCH;

-- M2-T04: CHECK SystemCheck.browser_status & NOT NULL session_id
BEGIN TRY BEGIN TRAN;
    DECLARE @ses1 INT = (SELECT TOP 1 session_id FROM dbo.ExamSession ORDER BY session_id);
    INSERT INTO dbo.SystemCheck (session_id, camera_status, microphone_status, browser_status, network_status, overall_result)
    VALUES (@ses1, 'Pass', 'Pass', 'Weak', 'Pass', 'Pass');
    ROLLBACK; PRINT 'FAIL M2-T04 invalid SystemCheck.browser_status accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS M2-T04 invalid SystemCheck.browser_status rejected'; END CATCH;

BEGIN TRY BEGIN TRAN;
    INSERT INTO dbo.SystemCheck (session_id, camera_status, microphone_status, browser_status, network_status, overall_result)
    VALUES (NULL, 'Pass', 'Pass', 'Pass', 'Pass', 'Pass');
    ROLLBACK; PRINT 'FAIL M2-T04b NULL SystemCheck.session_id accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS M2-T04b NULL SystemCheck.session_id rejected'; END CATCH;

-- M2-T05: Cross-module FK_ExamSession_Proctor
BEGIN TRY BEGIN TRAN;
    UPDATE dbo.ExamSession SET proctor_id = -99999 WHERE session_id = 1;
    ROLLBACK; PRINT 'FAIL M2-T05 invalid ExamSession.proctor_id accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS M2-T05 invalid ExamSession.proctor_id rejected by FK_ExamSession_Proctor'; END CATCH;

-- M2-T06: IdentityVerification CHECK (method = 'Manual' OR proctor_id IS NULL)
BEGIN TRY BEGIN TRAN;
    DECLARE @p1 INT = (SELECT TOP 1 proctor_id FROM dbo.Proctor ORDER BY proctor_id);
    INSERT INTO dbo.IdentityVerification (session_id, proctor_id, method, verification_time, outcome)
    VALUES (1, @p1, 'Automated', SYSDATETIME(), 'Verified');
    ROLLBACK; PRINT 'FAIL M2-T06 Automated verification with proctor_id accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS M2-T06 Automated verification with proctor_id rejected'; END CATCH;

-- M2-T07: Disconnection CHECK (reconnect_time > disconnect_time)
BEGIN TRY BEGIN TRAN;
    INSERT INTO dbo.Disconnection (session_id, instructor_id, disconnect_time, reconnect_time)
    VALUES (1, NULL, '2026-11-15 10:30:00', '2026-11-15 10:25:00');
    ROLLBACK; PRINT 'FAIL M2-T07 reconnect_time <= disconnect_time accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS M2-T07 reconnect_time <= disconnect_time rejected'; END CATCH;

-- M2-T08: Recording DEFAULT encryption_status = 'Encrypted' & UNIQUE file_reference
BEGIN TRAN;
    DECLARE @rec_t INT;
    INSERT INTO dbo.Recording (session_id, recording_type, file_reference, retention_status)
    VALUES (1, 'Screen', N's3://mersad-test/unique_m2_check.enc', 'Retained');
    SET @rec_t = SCOPE_IDENTITY();
    IF (SELECT encryption_status FROM dbo.Recording WHERE recording_id = @rec_t) = 'Encrypted'
        PRINT 'PASS M2-T08a Recording.encryption_status defaulted to Encrypted';
    ELSE
        PRINT 'FAIL M2-T08a Recording.encryption_status default missing';
ROLLBACK;

BEGIN TRY BEGIN TRAN;
    DECLARE @existing_ref NVARCHAR(400) = (SELECT TOP 1 file_reference FROM dbo.Recording);
    INSERT INTO dbo.Recording (session_id, recording_type, file_reference, retention_status)
    VALUES (1, 'Webcam', @existing_ref, 'Scheduled');
    ROLLBACK; PRINT 'FAIL M2-T08b duplicate Recording.file_reference accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS M2-T08b duplicate Recording.file_reference rejected'; END CATCH;

-- M2-T09: AIEvent CHECK severity_score (0..10)
BEGIN TRY BEGIN TRAN;
    DECLARE @r1 INT = (SELECT TOP 1 recording_id FROM dbo.Recording ORDER BY recording_id);
    INSERT INTO dbo.AIEvent (session_id, recording_id, event_type, event_time, severity_score)
    VALUES (1, @r1, 'Phone Detected', SYSDATETIME(), 12.50);
    ROLLBACK; PRINT 'FAIL M2-T09 AIEvent severity_score > 10 accepted';
END TRY BEGIN CATCH IF @@TRANCOUNT > 0 ROLLBACK;
    PRINT 'PASS M2-T09 AIEvent severity_score > 10 rejected'; END CATCH;
GO

PRINT '===== [M3] Integrity tables (Lab 6 DML & SELECT checks) =====';
GO

/* ---- Negative DML tests (expected to FAIL with constraint errors) ---- */

-- T16 UNIQUE violation: duplicate AcademicIntegrityCommittee.name
INSERT INTO AcademicIntegrityCommittee (name)
VALUES (N'Engineering & Computing Integrity Committee');
GO

-- T17 UNIQUE violation (1:1): Review.event_id already reviewed
INSERT INTO Review (event_id, reviewer_id, review_time, decision)
VALUES (1, 2, '2026-12-12 12:00', 'No Issue');
GO

-- T18 UNIQUE violation (1:1): StudentResponse.case_id already exists
INSERT INTO StudentResponse (case_id, response_text)
VALUES (1, N'Duplicate student response');
GO

-- T19 UNIQUE violation (1:0..1): Appeal.case_id already exists
INSERT INTO Appeal (case_id, appeal_date, appeal_reason)
VALUES (1, '2026-12-12 12:00', N'Second appeal for same case');
GO

-- T20 UNIQUE violation (1:0..1): CommitteeDecision.case_id already exists
INSERT INTO CommitteeDecision (case_id, decision_date, decision_outcome)
VALUES (1, '2026-12-12 12:00', 'No Violation');
GO

-- T21 FOREIGN KEY violation: ProctorAction referencing nonexistent AIEvent
INSERT INTO ProctorAction (event_id, proctor_id, action_type, action_time)
VALUES (99999, 1, 'Warning', '2026-12-12 12:00');
GO

-- T22 FOREIGN KEY violation on DELETE: IntegrityCase 1 has child rows
DELETE FROM IntegrityCase WHERE case_id = 1;
GO

-- T23 NOT NULL violation: Reviewer.name cannot be NULL
INSERT INTO Reviewer (name) VALUES (NULL);
GO

-- T24 CHECK violation (BR-12): response_due_date before opened_date
INSERT INTO IntegrityCase (student_id, exam_id, review_id, committee_id, opened_date, response_due_date)
VALUES (1, 1, 2, 1, '2026-12-15 10:00', '2026-12-10 10:00');
GO

-- T25 CHECK violation: invalid Review.decision
UPDATE Review SET decision = 'Guilty' WHERE review_id = 1;
GO

-- T26 CHECK violation: invalid ProctorAction.action_type
INSERT INTO ProctorAction (event_id, proctor_id, action_type, action_time)
VALUES (1, 1, 'Expulsion', '2026-12-12 12:00');
GO

-- T27 CHECK violation: invalid CommitteeDecision.decision_outcome
UPDATE CommitteeDecision SET decision_outcome = 'Expelled' WHERE decision_id = 1;
GO

/* ---- Positive DML + DEFAULT + cleanup cycle (leaves sample data clean) ---- */

-- T28 INSERT with column list (uses DEFAULT case_status = 'Open'), SELECT, UPDATE, DELETE
INSERT INTO IntegrityCase (student_id, exam_id, review_id, committee_id, opened_date, response_due_date)
VALUES (2, 1, 2, 1, '2026-12-18 10:00', '2026-12-25 10:00');

SELECT case_id, student_id, exam_id, review_id, case_status, opened_date, response_due_date, recording_deletion_date
FROM IntegrityCase
WHERE student_id = 2 AND review_id = 2 AND recording_deletion_date IS NULL;

UPDATE IntegrityCase
SET case_status = 'Under Review'
WHERE student_id = 2 AND review_id = 2;

SELECT case_id, case_status
FROM IntegrityCase
WHERE student_id = 2 AND review_id = 2;

DELETE FROM IntegrityCase
WHERE student_id = 2 AND review_id = 2;
GO

/* ---- Orphan checks using Lab 6 EXCEPT (all should return 0 rows) ---- */

-- T29a ProctorAction FK check against AIEvent and Proctor
SELECT event_id FROM ProctorAction
EXCEPT
SELECT event_id FROM AIEvent;

SELECT proctor_id FROM ProctorAction
EXCEPT
SELECT proctor_id FROM Proctor;

-- T29b Review FK check against AIEvent and Reviewer
SELECT event_id FROM Review
EXCEPT
SELECT event_id FROM AIEvent;

SELECT reviewer_id FROM Review
EXCEPT
SELECT reviewer_id FROM Reviewer;

-- T29c IntegrityCase FK check against Student, Exam, Review, AcademicIntegrityCommittee
SELECT student_id FROM IntegrityCase
EXCEPT
SELECT student_id FROM Student;

SELECT exam_id FROM IntegrityCase
EXCEPT
SELECT exam_id FROM Exam;

SELECT review_id FROM IntegrityCase
EXCEPT
SELECT review_id FROM Review;

SELECT committee_id FROM IntegrityCase
EXCEPT
SELECT committee_id FROM AcademicIntegrityCommittee;

-- T29d Child tables FK check against IntegrityCase
SELECT case_id FROM StudentResponse
EXCEPT
SELECT case_id FROM IntegrityCase;

SELECT case_id FROM Appeal
EXCEPT
SELECT case_id FROM IntegrityCase;

SELECT case_id FROM CaseNotification
EXCEPT
SELECT case_id FROM IntegrityCase;

SELECT case_id FROM CommitteeDecision
EXCEPT
SELECT case_id FROM IntegrityCase;
GO
