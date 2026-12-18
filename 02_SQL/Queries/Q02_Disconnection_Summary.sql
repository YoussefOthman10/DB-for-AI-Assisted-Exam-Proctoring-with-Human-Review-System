USE MERSAD_DB;
GO

SELECT es.session_id AS SessionID,
       es.student_id AS StudentID,
       es.exam_id AS ExamID,
       es.start_time AS SessionStartTime,
       es.end_time AS SessionEndTime,
       es.identity_check_result AS IdentityCheckResult,
       COUNT(d.disconnection_id) AS DisconnectionCount,
       COALESCE(SUM(DATEDIFF(MINUTE, d.disconnect_time,
                            d.reconnect_time)), 0) AS TotalReconnectMinutes
FROM dbo.ExamSession es
LEFT JOIN dbo.Disconnection d
ON es.session_id = d.session_id
GROUP BY es.session_id,
         es.student_id,
         es.exam_id,
         es.start_time,
         es.end_time,
         es.identity_check_result
ORDER BY DisconnectionCount DESC, es.session_id ASC;

GO
