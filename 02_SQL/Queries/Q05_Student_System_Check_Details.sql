/* =====================================================================
   Q05 - Student System Check Details                    Owner: Member 1
   Technique : three-table INNER JOIN (Student, ExamSession, SystemCheck)
   Join path : Student.student_id     = ExamSession.student_id   (Participates_In)
               ExamSession.session_id = SystemCheck.session_id   (Runs_Check)

   Explanation
   -----------
   Before an exam each session runs one or more system checks (camera,
   microphone, browser, network). This query lists every check together
   with the student who ran it and the session it belongs to, so a proctor
   or support staff member can see exactly which component failed for
   which student and whether a retry later passed.

   * INNER JOIN keeps only sessions that actually have at least one check
     and only students who have such sessions.
   * Repeated checks for the same session appear as separate rows ordered
     by check_time, which shows the retry history (e.g. a failed camera
     check followed by a passing one).
   * Session start/end times are shown so a check can be compared with
     when the exam actually started.
   ===================================================================== */

USE MERSAD_DB;
GO

SELECT
    s.student_id                AS [Student ID],
    s.name                      AS [Student Name],
    es.session_id               AS [Session ID],
    es.exam_id                  AS [Exam ID],
    es.start_time               AS [Session Start],
    es.identity_check_result    AS [Identity Check],
    sc.check_id                 AS [Check ID],
    sc.check_time               AS [Check Time],
    sc.camera_status            AS [Camera],
    sc.microphone_status        AS [Microphone],
    sc.browser_status           AS [Browser],
    sc.network_status           AS [Network],
    sc.overall_result           AS [Overall Result]
FROM Student AS s
INNER JOIN ExamSession AS es
        ON es.student_id = s.student_id
INNER JOIN SystemCheck AS sc
        ON sc.session_id = es.session_id
ORDER BY s.name, es.session_id, sc.check_time;
GO
