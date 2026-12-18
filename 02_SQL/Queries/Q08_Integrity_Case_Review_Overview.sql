

USE MERSAD_DB;
GO

SELECT
    ic.case_id                  AS [Case ID],
    ic.student_id               AS [Student ID],
    ic.exam_id                  AS [Exam ID],
    ic.case_status              AS [Case Status],
    ic.opened_date              AS [Opened Date],
    ic.response_due_date        AS [Response Due Date],
    ic.recording_deletion_date  AS [Recording Deletion Date],
    r.review_id                 AS [Review ID],
    r.event_id                  AS [Event ID],
    r.reviewer_id               AS [Reviewer ID],
    r.decision                  AS [Review Decision],
    r.review_time               AS [Review Time],
    r.review_notes              AS [Review Notes],
    aic.committee_id            AS [Committee ID],
    aic.name                    AS [Committee Name]
FROM IntegrityCase ic,
     Review r,
     AcademicIntegrityCommittee aic
WHERE ic.review_id    = r.review_id
  AND ic.committee_id = aic.committee_id
ORDER BY ic.case_id;
GO
