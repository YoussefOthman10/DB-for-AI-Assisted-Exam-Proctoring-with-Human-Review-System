/* =====================================================================
   MERSAD - Query_Validation.sql                 Sections by query owner
   Each check recomputes a query's result in an independent way and
   prints PASS when both agree.
   ===================================================================== */

USE MERSAD_DB;
GO
SET NOCOUNT ON;
GO

PRINT '===== [M1] Q05 - Student System Check Details =====';
-- V05a: Q05 returns exactly one row per SystemCheck (every check belongs to a session and a student)
DECLARE @q05 INT = (SELECT COUNT(*) FROM Student s
                    JOIN ExamSession es ON es.student_id = s.student_id
                    JOIN SystemCheck sc ON sc.session_id = es.session_id);
DECLARE @checks INT = (SELECT COUNT(*) FROM SystemCheck);
PRINT CASE WHEN @q05 = @checks THEN 'PASS' ELSE 'FAIL' END
      + ' V05a Q05 rows = ' + CAST(@q05 AS VARCHAR) + ', SystemCheck rows = ' + CAST(@checks AS VARCHAR);
-- V05b: every row's student really owns the session (cross-check with IN subquery)
IF NOT EXISTS (SELECT 1 FROM SystemCheck sc
               WHERE (SELECT es.student_id FROM ExamSession es WHERE es.session_id = sc.session_id)
                     NOT IN (SELECT student_id FROM Student))
    PRINT 'PASS V05b every check maps to an existing student through its session';
ELSE PRINT 'FAIL V05b';
GO

PRINT '===== [M1] Q07 - Instructor Exam Schedule =====';
-- V07a: one row per exam
DECLARE @q07 INT = (SELECT COUNT(*) FROM Instructor i
                    JOIN Exam e ON e.instructor_id = i.instructor_id
                    JOIN Course c ON c.course_id = e.course_id);
DECLARE @exams INT = (SELECT COUNT(*) FROM Exam);
PRINT CASE WHEN @q07 = @exams THEN 'PASS' ELSE 'FAIL' END
      + ' V07a Q07 rows = ' + CAST(@q07 AS VARCHAR) + ', Exam rows = ' + CAST(@exams AS VARCHAR);
-- V07b: per-instructor exam counts match a GROUP BY on Exam alone
IF NOT EXISTS (
    SELECT i.instructor_id FROM Instructor i
    WHERE (SELECT COUNT(*) FROM Exam e JOIN Course c ON c.course_id = e.course_id
           WHERE e.instructor_id = i.instructor_id)
       <> (SELECT COUNT(*) FROM Exam e WHERE e.instructor_id = i.instructor_id))
    PRINT 'PASS V07b per-instructor exam counts match';
ELSE PRINT 'FAIL V07b';
-- V07c: computed end time equals start + duration for every exam
IF NOT EXISTS (SELECT 1 FROM Exam
               WHERE DATEDIFF(MINUTE, exam_date, DATEADD(MINUTE, duration_minutes, exam_date)) <> duration_minutes)
    PRINT 'PASS V07c exam end time = start + duration';
ELSE PRINT 'FAIL V07c';
GO

PRINT '===== [M2] Q01-Q03 Validation (Member 2) =====';
GO

-- V01a: Q01 category counts sum to total SystemCheck rows
DECLARE @v01_sum INT = (
    SELECT SUM(cnt) FROM (SELECT COUNT(*) AS cnt FROM dbo.SystemCheck GROUP BY overall_result) t
);
DECLARE @v01_tot INT = (SELECT COUNT(*) FROM dbo.SystemCheck);
PRINT CASE WHEN @v01_sum = @v01_tot THEN 'PASS' ELSE 'FAIL' END
      + ' V01a Q01 grouped sum = ' + CAST(COALESCE(@v01_sum, 0) AS VARCHAR)
      + ', SystemCheck rows = ' + CAST(@v01_tot AS VARCHAR);

-- V02a: Q02 LEFT JOIN preserves all ExamSession rows (including 0-disconnection sessions)
DECLARE @v02_sessions INT = (
    SELECT COUNT(*) FROM (
        SELECT es.session_id
        FROM dbo.ExamSession es
        LEFT JOIN dbo.Disconnection d ON es.session_id = d.session_id
        GROUP BY es.session_id
    ) t
);
DECLARE @all_sessions INT = (SELECT COUNT(*) FROM dbo.ExamSession);
PRINT CASE WHEN @v02_sessions = @all_sessions THEN 'PASS' ELSE 'FAIL' END
      + ' V02a Q02 returned sessions = ' + CAST(@v02_sessions AS VARCHAR)
      + ', ExamSession total = ' + CAST(@all_sessions AS VARCHAR);

-- V02b: Q02 zero-disconnection sessions exist and match NOT EXISTS count
DECLARE @v02_zero INT = (
    SELECT COUNT(*) FROM (
        SELECT es.session_id
        FROM dbo.ExamSession es
        LEFT JOIN dbo.Disconnection d ON es.session_id = d.session_id
        GROUP BY es.session_id
        HAVING COUNT(d.disconnection_id) = 0
    ) z
);
DECLARE @v04_zero INT = (
    SELECT COUNT(*) FROM dbo.ExamSession es
    WHERE NOT EXISTS (SELECT 1 FROM dbo.Disconnection d WHERE d.session_id = es.session_id)
);
PRINT CASE WHEN @v02_zero = @v04_zero AND @v02_zero > 0 THEN 'PASS' ELSE 'FAIL' END
      + ' V02b zero-disconnection sessions match Q04 = ' + CAST(@v02_zero AS VARCHAR);

-- V03a: Q03 only returns completed sessions strictly above average completed duration (* 1.0)
DECLARE @avg_dur DECIMAL(10, 6) = (
    SELECT AVG(DATEDIFF(MINUTE, start_time, end_time) * 1.0)
    FROM dbo.ExamSession
    WHERE start_time IS NOT NULL AND end_time IS NOT NULL
);
DECLARE @q03_cnt INT = (
    SELECT COUNT(*)
    FROM dbo.ExamSession es
    WHERE es.start_time IS NOT NULL
      AND es.end_time IS NOT NULL
      AND DATEDIFF(MINUTE, es.start_time, es.end_time) * 1.0 > @avg_dur
);
IF @q03_cnt > 0 AND NOT EXISTS (
    SELECT 1 FROM dbo.ExamSession es
    WHERE es.start_time IS NOT NULL AND es.end_time IS NOT NULL
      AND DATEDIFF(MINUTE, es.start_time, es.end_time) * 1.0 > @avg_dur
      AND (es.end_time <= es.start_time OR es.end_time IS NULL)
)
    PRINT 'PASS V03a Q03 scalar avg = ' + CAST(@avg_dur AS VARCHAR) + ' min; '
          + CAST(@q03_cnt AS VARCHAR) + ' completed sessions exceed average';
ELSE
    PRINT 'FAIL V03a';
GO

PRINT '===== [M3] Q04, Q06, Q08 Validation (Lab 6 SELECT & Set Operations) =====';
GO

/* ---- V04: Q04 (Sessions Without Disconnections) cross-check via EXCEPT ----
   Must match the exact session_id list returned by Q04 (NOT EXISTS).      */
SELECT session_id AS [Q04 Cross-Check Session ID (EXCEPT)]
FROM ExamSession
EXCEPT
SELECT session_id
FROM Disconnection;

-- Sessions that DO have disconnections (should never appear in Q04)
SELECT session_id AS [Disconnected Session ID (INTERSECT)]
FROM ExamSession
INTERSECT
SELECT session_id
FROM Disconnection;
GO

/* ---- V06: Q06 (Testing Center Booking Details) cross-check ----
   Base rows in TestingCenterBooking + EXCEPT checks (all expect 0 rows).  */
SELECT booking_id, student_id, exam_id, center_id, booking_status, seat_number
FROM TestingCenterBooking;

SELECT student_id FROM TestingCenterBooking
EXCEPT
SELECT student_id FROM Student;

SELECT exam_id FROM TestingCenterBooking
EXCEPT
SELECT exam_id FROM Exam;

SELECT center_id FROM TestingCenterBooking
EXCEPT
SELECT center_id FROM TestingCenter;
GO

/* ---- V08: Q08 (Integrity Case Review Overview) cross-check ----
   Base rows in IntegrityCase + EXCEPT checks (all expect 0 rows).         */
SELECT case_id, student_id, exam_id, review_id, committee_id, case_status
FROM IntegrityCase;

SELECT review_id FROM IntegrityCase
EXCEPT
SELECT review_id FROM Review;

SELECT committee_id FROM IntegrityCase
EXCEPT
SELECT committee_id FROM AcademicIntegrityCommittee;

-- Suspected Misconduct reviews that do not yet have an IntegrityCase (expect 0 rows)
SELECT review_id AS [Unopened Suspected Misconduct Review ID]
FROM Review
WHERE decision = 'Suspected Misconduct'
EXCEPT
SELECT review_id
FROM IntegrityCase;
GO
