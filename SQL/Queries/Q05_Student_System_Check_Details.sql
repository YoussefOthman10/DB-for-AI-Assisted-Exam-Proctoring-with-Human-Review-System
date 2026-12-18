-- Query05: Student System Check Details
-- Purpose: Lists every pre-exam system check each student ran for each exam session.
-- Tables: Student, ExamSession, SystemCheck (join of three relations).
-- How: Student joins ExamSession on student_id, then ExamSession joins SystemCheck on session_id.
-- Output: student, session start and identity check result, plus each check's camera,
--         microphone, browser, network status and overall result.
-- Order: by student name, then session, then check time, so retries show in sequence.
-- Use: helps proctors see which students had technical problems before their exam.


USE MersadDB;
GO


SELECT s.student_id AS Student_ID,
       s.name AS Student_Name,
       es.session_id AS Session_ID,
       es.exam_id AS Exam_ID,
       es.start_time AS Session_Start,
       es.identity_check_result AS Identity_Check,
       sc.check_id AS Check_ID,
       sc.check_time AS Check_Time,
       sc.camera_status AS Camera,
       sc.microphone_status AS Microphone,
       sc.browser_status AS Browser,
       sc.network_status AS Network,
       sc.overall_result AS Overall_Result
FROM Student s
JOIN ExamSession es ON s.student_id = es.student_id
JOIN SystemCheck sc ON es.session_id = sc.session_id
ORDER BY s.name, es.session_id, sc.check_time;
GO