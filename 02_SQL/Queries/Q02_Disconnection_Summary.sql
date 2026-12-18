/* ============================================================================
   MERSAD: AI-Assisted Exam Proctoring with Human Review
   Query ID: Q02
   File:     Q02_Disconnection_Summary.sql
   Owner:    Member 2 - Monitoring & Technical
   Category: Aggregate Query with LEFT JOIN (COUNT + GROUP BY)

   Purpose:
     Summarizes connectivity interruptions per ExamSession. Uses LEFT JOIN so
     sessions with zero disconnections appear with DisconnectionCount = 0.
     Derives total outage duration dynamically using DATEDIFF(MINUTE, ...)
     because Disconnection.duration_minutes is intentionally not stored.
   ============================================================================ */

USE MERSAD_DB;
GO

SELECT
    es.session_id AS SessionID,
    es.student_id AS StudentID,
    es.exam_id AS ExamID,
    es.start_time AS SessionStartTime,
    es.end_time AS SessionEndTime,
    es.identity_check_result AS IdentityCheckResult,
    COUNT(d.disconnection_id) AS DisconnectionCount,
    COALESCE(
        SUM(DATEDIFF(MINUTE, d.disconnect_time, d.reconnect_time)),
        0
    ) AS TotalReconnectMinutes
FROM dbo.ExamSession AS es
LEFT JOIN dbo.Disconnection AS d
    ON es.session_id = d.session_id
GROUP BY
    es.session_id,
    es.student_id,
    es.exam_id,
    es.start_time,
    es.end_time,
    es.identity_check_result
ORDER BY
    DisconnectionCount DESC,
    es.session_id ASC;
GO
