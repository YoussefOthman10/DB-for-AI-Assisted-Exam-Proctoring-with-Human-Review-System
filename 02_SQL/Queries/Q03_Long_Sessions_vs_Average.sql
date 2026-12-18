/* ============================================================================
   MERSAD: AI-Assisted Exam Proctoring with Human Review
   Query ID: Q03
   File:     Q03_Long_Sessions_vs_Average.sql
   Owner:    Member 2 - Monitoring & Technical
   Category: Subquery (Scalar Subquery with Dynamic Duration Calculation)

   Purpose:
     Retrieves completed ExamSession rows (start_time and end_time both set)
     whose elapsed duration in minutes exceeds the overall average completed
     session duration computed via a scalar subquery.
     Casts duration to DECIMAL(10, 2) inside AVG() to avoid integer truncation.
   ============================================================================ */

USE MERSAD_DB;
GO

SELECT
    es.session_id AS SessionID,
    es.student_id AS StudentID,
    es.exam_id AS ExamID,
    es.start_time AS SessionStartTime,
    es.end_time AS SessionEndTime,
    DATEDIFF(MINUTE, es.start_time, es.end_time) AS SessionDurationMinutes,
    (
        SELECT CAST(
            AVG(CAST(DATEDIFF(MINUTE, sub.start_time, sub.end_time) AS DECIMAL(10, 2)))
            AS DECIMAL(10, 2)
        )
        FROM dbo.ExamSession AS sub
        WHERE sub.start_time IS NOT NULL
          AND sub.end_time IS NOT NULL
    ) AS OverallAvgDurationMinutes
FROM dbo.ExamSession AS es
WHERE es.start_time IS NOT NULL
  AND es.end_time IS NOT NULL
  AND CAST(DATEDIFF(MINUTE, es.start_time, es.end_time) AS DECIMAL(10, 2)) > (
      SELECT AVG(CAST(DATEDIFF(MINUTE, sub.start_time, sub.end_time) AS DECIMAL(10, 2)))
      FROM dbo.ExamSession AS sub
      WHERE sub.start_time IS NOT NULL
        AND sub.end_time IS NOT NULL
  )
ORDER BY
    SessionDurationMinutes DESC,
    es.session_id ASC;
GO
