/* ============================================================================
   MERSAD: AI-Assisted Exam Proctoring with Human Review
   Query ID: Q01
   File:     Q01_System_Check_Summary.sql
   Owner:    Member 2 - Monitoring & Technical
   Category: Aggregate Query (COUNT + GROUP BY)

   Purpose:
     Summarizes pre-exam SystemCheck records grouped by overall_result
     ('Pass', 'Warning', 'Fail'), showing total checks and distinct sessions
     evaluated per category.
   ============================================================================ */

USE MERSAD_DB;
GO

SELECT
    sc.overall_result AS OverallResult,
    COUNT(*) AS TotalChecks,
    COUNT(DISTINCT sc.session_id) AS DistinctSessionsChecked
FROM dbo.SystemCheck AS sc
GROUP BY
    sc.overall_result
ORDER BY
    TotalChecks DESC,
    sc.overall_result ASC;
GO
