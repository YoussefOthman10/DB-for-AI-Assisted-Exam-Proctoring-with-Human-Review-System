

USE MERSAD_DB;
GO

SELECT
    es.session_id               AS [Session ID],
    es.student_id               AS [Student ID],
    es.exam_id                  AS [Exam ID],
    es.proctor_id               AS [Proctor ID],
    es.start_time               AS [Start Time],
    es.end_time                 AS [End Time],
    es.identity_check_result    AS [Identity Check]
FROM ExamSession es
WHERE NOT EXISTS (
    SELECT 1
    FROM Disconnection d
    WHERE d.session_id = es.session_id
)
ORDER BY es.session_id;
GO
