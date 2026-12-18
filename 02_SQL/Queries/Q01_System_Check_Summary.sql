USE MERSAD_DB;
GO

SELECT overall_result AS OverallResult,
       COUNT(*) AS TotalChecks,
       COUNT(DISTINCT session_id) AS DistinctSessionsChecked
FROM dbo.SystemCheck sc
GROUP BY overall_result
ORDER BY TotalChecks DESC, overall_result ASC;

GO
