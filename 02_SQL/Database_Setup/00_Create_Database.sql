/* =====================================================================
   MERSAD - AI-Assisted Exam Proctoring with Human Review
   C-DE312 Introduction to Database Systems - Fall 2026 - Team 22
   File   : 00_Create_Database.sql
   Owner  : Member 1 (Schema & Build Coordinator)
   Purpose: Create the shared MERSAD database and select it.
   Run order (master build):
       00_Create_Database.sql
       01_Create_Core_Tables.sql          (Member 1)
       02_Create_Monitoring_Tables.sql    (Member 2)
       03_Create_Integrity_Tables.sql     (Member 3)
       04_Create_ExamAllowedMaterial.sql  (Member 1)
   WARNING: re-running this script DROPS and recreates MERSAD_DB.
   ===================================================================== */

USE master;
GO

IF DB_ID(N'MERSAD_DB') IS NOT NULL
BEGIN
    -- Kick out open connections (e.g. a running GUI) so the drop succeeds.
    ALTER DATABASE MERSAD_DB SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
    DROP DATABASE MERSAD_DB;
END
GO

CREATE DATABASE MERSAD_DB;
GO

USE MERSAD_DB;
GO

PRINT 'MERSAD_DB created and selected.';
GO
