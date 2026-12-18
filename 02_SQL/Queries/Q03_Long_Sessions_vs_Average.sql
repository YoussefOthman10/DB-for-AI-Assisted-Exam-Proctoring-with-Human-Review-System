USE MERSAD_DB;
GO

SELECT es.session_id AS SessionID,
       es.student_id AS StudentID,
       es.exam_id AS ExamID,
       es.start_time AS SessionStartTime,
       es.end_time AS SessionEndTime,
       DATEDIFF(MINUTE, es.start_time, es.end_time) AS SessionDurationMinutes,
       (SELECT AVG(DATEDIFF(MINUTE, sub.start_time, sub.end_time) * 1.0)
        FROM dbo.ExamSession sub
        WHERE sub.start_time IS NOT NULL
          AND sub.end_time IS NOT NULL) AS OverallAvgDurationMinutes
FROM dbo.ExamSession es
WHERE es.start_time IS NOT NULL
  AND es.end_time IS NOT NULL
  AND DATEDIFF(MINUTE, es.start_time, es.end_time) * 1.0 >
      (SELECT AVG(DATEDIFF(MINUTE, sub.start_time, sub.end_time) * 1.0)
       FROM dbo.ExamSession sub
       WHERE sub.start_time IS NOT NULL
         AND sub.end_time IS NOT NULL)
ORDER BY SessionDurationMinutes DESC, es.session_id ASC;

GO
