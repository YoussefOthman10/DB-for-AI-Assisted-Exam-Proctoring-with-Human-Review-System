/* =====================================================================
   MERSAD - AI-Assisted Exam Proctoring with Human Review
   C-DE312 Introduction to Database Systems - Fall 2026 - Team 22
   File   : 04_Create_ExamAllowedMaterial.sql
   Owner  : Member 1
   Purpose: Normalize the multivalued attribute Exam.allowed_materials
            (double oval in the ERD) into its own relation.
            One row per (exam, material) pair - storing comma-separated
            lists in one column is prohibited (1NF).
   Depends: Exam (01_Create_Core_Tables.sql)
   ===================================================================== */

USE MERSAD_DB;
GO

CREATE TABLE ExamAllowedMaterial (
    exam_id         INT             NOT NULL,
    material_name   NVARCHAR(100)   NOT NULL,

    -- composite key: the owner's key + the multivalued attribute value
    CONSTRAINT PK_ExamAllowedMaterial PRIMARY KEY (exam_id, material_name),
    -- materials have no meaning without their exam: delete them with it
    CONSTRAINT FK_ExamAllowedMaterial_Exam FOREIGN KEY (exam_id)
        REFERENCES Exam (exam_id) ON DELETE CASCADE,
    CONSTRAINT CK_ExamAllowedMaterial_Name CHECK (LEN(LTRIM(RTRIM(material_name))) > 0)
);
GO

PRINT '04_Create_ExamAllowedMaterial.sql: ExamAllowedMaterial created.';
GO
