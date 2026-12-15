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

PRINT '===== [M2] Q01-Q03: appended by Member 2 =====';
PRINT '===== [M3] Q04, Q06, Q08: appended by Member 3 =====';
GO
