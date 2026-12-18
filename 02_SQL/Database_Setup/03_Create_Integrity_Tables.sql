/* =====================================================================
   MERSAD - AI-Assisted Exam Proctoring with Human Review
   C-DE312 Introduction to Database Systems - Fall 2026 - Team 22
   File   : 03_Create_Integrity_Tables.sql
   Owner  : Member 3 (Review & Academic Integrity Management)
   Tables : ProctorAction, Reviewer, Review, AcademicIntegrityCommittee,
            IntegrityCase, StudentResponse, Appeal, CaseNotification,
            CommitteeDecision
   Depends: 01_Create_Core_Tables.sql (Student, Exam)
            02_Create_Monitoring_Tables.sql (Proctor, AIEvent)

   ER-to-relational mapping decisions for this file
   ------------------------------------------------
   Triggers     AIEvent 1 : N ProctorAction          -> ProctorAction.event_id (NOT NULL)
   Performs     Proctor 1 : N ProctorAction          -> ProctorAction.proctor_id (NOT NULL)
   Is_Reviewed_In AIEvent 1 : 1 Review               -> Review.event_id (NOT NULL, UNIQUE)
   Conducts     Reviewer 1 : N Review                -> Review.reviewer_id (NOT NULL)
   Involves     Student 1 : N IntegrityCase          -> IntegrityCase.student_id (NOT NULL)
   Concerns     Exam 1 : N IntegrityCase             -> IntegrityCase.exam_id (NOT NULL)
   Based_On     Review 1 : N IntegrityCase           -> IntegrityCase.review_id (NOT NULL)
   Reviewed_By  AcademicIntegrityCommittee 1 : N IntegrityCase
                                                     -> IntegrityCase.committee_id (NOT NULL)
   Receives     IntegrityCase 1 : 1 StudentResponse  -> StudentResponse.case_id (NOT NULL, UNIQUE)
   Has_Appeal   IntegrityCase 1 : 0..1 Appeal        -> Appeal.case_id (NOT NULL, UNIQUE)
   Notifies     IntegrityCase 1 : N CaseNotification -> CaseNotification.case_id (NOT NULL)
   Has_Decision IntegrityCase 1 : 0..1 CommitteeDecision
                                                     -> CommitteeDecision.case_id (NOT NULL, UNIQUE)

   Architectural rule: Human-in-the-loop governance.
   AIEvent flags are evidence only; all proctor interventions, human
   reviews, integrity cases, appeals, and committee decisions are tracked
   separately from AI events.

   Data types: DATETIME2(0) for every date/time (never TIMESTAMP).
   ===================================================================== */

USE MERSAD_DB;
GO

/* ---------------------------------------------------------------------
   1) ProctorAction  (depends on AIEvent, Proctor)
   Live proctor interventions triggered by AI flags.
   --------------------------------------------------------------------- */
CREATE TABLE ProctorAction (
    action_id       INT IDENTITY(1,1)   NOT NULL,
    event_id        INT                 NOT NULL,   -- Triggers
    proctor_id      INT                 NOT NULL,   -- Performs
    action_type     VARCHAR(20)         NOT NULL,
    action_time     DATETIME2(0)        NOT NULL,
    warning_text    NVARCHAR(300)       NULL,

    CONSTRAINT PK_ProctorAction PRIMARY KEY (action_id),
    CONSTRAINT FK_ProctorAction_AIEvent FOREIGN KEY (event_id)
        REFERENCES AIEvent (event_id),
    CONSTRAINT FK_ProctorAction_Proctor FOREIGN KEY (proctor_id)
        REFERENCES Proctor (proctor_id),
    CONSTRAINT CK_ProctorAction_Type CHECK (action_type IN
        ('Warning', 'Observation', 'Escalation'))
);
GO

/* ---------------------------------------------------------------------
   2) Reviewer  (no dependencies)
   Human reviewers who classify flagged AI events.
   --------------------------------------------------------------------- */
CREATE TABLE Reviewer (
    reviewer_id     INT IDENTITY(1,1)   NOT NULL,
    name            NVARCHAR(100)       NOT NULL,

    CONSTRAINT PK_Reviewer PRIMARY KEY (reviewer_id),
    CONSTRAINT CK_Reviewer_Name CHECK (LEN(LTRIM(RTRIM(name))) > 0)
);
GO

/* ---------------------------------------------------------------------
   3) Review  (depends on AIEvent, Reviewer)
   Human classification of a flagged event (1:1 with AIEvent).
   --------------------------------------------------------------------- */
CREATE TABLE Review (
    review_id       INT IDENTITY(1,1)   NOT NULL,
    event_id        INT                 NOT NULL,   -- Is_Reviewed_In (1:1)
    reviewer_id     INT                 NOT NULL,   -- Conducts
    review_time     DATETIME2(0)        NOT NULL,
    decision        VARCHAR(25)         NOT NULL,
    review_notes    NVARCHAR(1000)      NULL,

    CONSTRAINT PK_Review PRIMARY KEY (review_id),
    CONSTRAINT UQ_Review_Event UNIQUE (event_id),
    CONSTRAINT FK_Review_AIEvent FOREIGN KEY (event_id)
        REFERENCES AIEvent (event_id),
    CONSTRAINT FK_Review_Reviewer FOREIGN KEY (reviewer_id)
        REFERENCES Reviewer (reviewer_id),
    CONSTRAINT CK_Review_Decision CHECK (decision IN
        ('No Issue', 'Minor Issue', 'Suspected Misconduct'))
);
GO

/* ---------------------------------------------------------------------
   4) AcademicIntegrityCommittee  (no dependencies)
   Committees that review and decide referred integrity cases.
   --------------------------------------------------------------------- */
CREATE TABLE AcademicIntegrityCommittee (
    committee_id    INT IDENTITY(1,1)   NOT NULL,
    name            NVARCHAR(100)       NOT NULL,

    CONSTRAINT PK_AcademicIntegrityCommittee PRIMARY KEY (committee_id),
    CONSTRAINT UQ_AcademicIntegrityCommittee_Name UNIQUE (name),
    CONSTRAINT CK_AcademicIntegrityCommittee_Name CHECK (LEN(LTRIM(RTRIM(name))) > 0)
);
GO

/* ---------------------------------------------------------------------
   5) IntegrityCase  (depends on Student, Exam, Review, AcademicIntegrityCommittee)
   Formal case opened from a human review.
   --------------------------------------------------------------------- */
CREATE TABLE IntegrityCase (
    case_id                 INT IDENTITY(1,1)   NOT NULL,
    student_id              INT                 NOT NULL,   -- Involves
    exam_id                 INT                 NOT NULL,   -- Concerns
    review_id               INT                 NOT NULL,   -- Based_On
    committee_id            INT                 NOT NULL,   -- Reviewed_By
    case_status             VARCHAR(20)         NOT NULL
        CONSTRAINT DF_IntegrityCase_Status DEFAULT ('Open'),
    opened_date             DATETIME2(0)        NOT NULL
        CONSTRAINT DF_IntegrityCase_OpenedDate DEFAULT (SYSDATETIME()),
    response_due_date       DATETIME2(0)        NOT NULL,
    recording_deletion_date DATETIME2(0)        NULL,

    CONSTRAINT PK_IntegrityCase PRIMARY KEY (case_id),
    CONSTRAINT FK_IntegrityCase_Student FOREIGN KEY (student_id)
        REFERENCES Student (student_id),
    CONSTRAINT FK_IntegrityCase_Exam FOREIGN KEY (exam_id)
        REFERENCES Exam (exam_id),
    CONSTRAINT FK_IntegrityCase_Review FOREIGN KEY (review_id)
        REFERENCES Review (review_id),
    CONSTRAINT FK_IntegrityCase_Committee FOREIGN KEY (committee_id)
        REFERENCES AcademicIntegrityCommittee (committee_id),
    CONSTRAINT CK_IntegrityCase_Status CHECK (case_status IN
        ('Open', 'Awaiting Response', 'Under Review', 'Decided', 'Closed')),
    -- BR-12: response due date cannot precede case opening date (7-day response window)
    CONSTRAINT CK_IntegrityCase_ResponseDueDate CHECK (response_due_date >= opened_date)
);
GO

/* ---------------------------------------------------------------------
   6) StudentResponse  (depends on IntegrityCase; 1:1 with IntegrityCase)
   Student's written explanation submitted for a case.
   --------------------------------------------------------------------- */
CREATE TABLE StudentResponse (
    response_id     INT IDENTITY(1,1)   NOT NULL,
    case_id         INT                 NOT NULL,   -- Receives (1:1)
    response_text   NVARCHAR(MAX)       NOT NULL,
    submitted_at    DATETIME2(0)        NOT NULL
        CONSTRAINT DF_StudentResponse_SubmittedAt DEFAULT (SYSDATETIME()),

    CONSTRAINT PK_StudentResponse PRIMARY KEY (response_id),
    CONSTRAINT UQ_StudentResponse_Case UNIQUE (case_id),
    CONSTRAINT FK_StudentResponse_IntegrityCase FOREIGN KEY (case_id)
        REFERENCES IntegrityCase (case_id)
);
GO

/* ---------------------------------------------------------------------
   7) Appeal  (depends on IntegrityCase; 1:0..1 with IntegrityCase)
   At most one formal appeal per integrity case.
   --------------------------------------------------------------------- */
CREATE TABLE Appeal (
    appeal_id       INT IDENTITY(1,1)   NOT NULL,
    case_id         INT                 NOT NULL,   -- Has_Appeal (1:0..1)
    appeal_date     DATETIME2(0)        NOT NULL,
    appeal_reason   NVARCHAR(1000)      NOT NULL,
    appeal_outcome  VARCHAR(15)         NOT NULL
        CONSTRAINT DF_Appeal_Outcome DEFAULT ('Pending'),

    CONSTRAINT PK_Appeal PRIMARY KEY (appeal_id),
    CONSTRAINT UQ_Appeal_Case UNIQUE (case_id),
    CONSTRAINT FK_Appeal_IntegrityCase FOREIGN KEY (case_id)
        REFERENCES IntegrityCase (case_id),
    CONSTRAINT CK_Appeal_Outcome CHECK (appeal_outcome IN
        ('Pending', 'Upheld', 'Rejected'))
);
GO

/* ---------------------------------------------------------------------
   8) CaseNotification  (depends on IntegrityCase)
   Notices sent to the student regarding an integrity case.
   --------------------------------------------------------------------- */
CREATE TABLE CaseNotification (
    notification_id INT IDENTITY(1,1)   NOT NULL,
    case_id         INT                 NOT NULL,   -- Notifies
    channel         VARCHAR(10)         NOT NULL,
    sent_at         DATETIME2(0)        NOT NULL,
    delivery_status VARCHAR(10)         NOT NULL,

    CONSTRAINT PK_CaseNotification PRIMARY KEY (notification_id),
    CONSTRAINT FK_CaseNotification_IntegrityCase FOREIGN KEY (case_id)
        REFERENCES IntegrityCase (case_id),
    CONSTRAINT CK_CaseNotification_Channel CHECK (channel IN
        ('Email', 'Portal', 'SMS')),
    CONSTRAINT CK_CaseNotification_DeliveryStatus CHECK (delivery_status IN
        ('Sent', 'Delivered', 'Failed'))
);
GO

/* ---------------------------------------------------------------------
   9) CommitteeDecision  (depends on IntegrityCase; 1:0..1 with IntegrityCase)
   Final human academic integrity decision on a case.
   --------------------------------------------------------------------- */
CREATE TABLE CommitteeDecision (
    decision_id         INT IDENTITY(1,1)   NOT NULL,
    case_id             INT                 NOT NULL,   -- Has_Decision (1:0..1)
    decision_date       DATETIME2(0)        NOT NULL,
    decision_outcome    VARCHAR(25)         NOT NULL,

    CONSTRAINT PK_CommitteeDecision PRIMARY KEY (decision_id),
    CONSTRAINT UQ_CommitteeDecision_Case UNIQUE (case_id),
    CONSTRAINT FK_CommitteeDecision_IntegrityCase FOREIGN KEY (case_id)
        REFERENCES IntegrityCase (case_id),
    CONSTRAINT CK_CommitteeDecision_Outcome CHECK (decision_outcome IN
        ('No Violation', 'Violation - Warning', 'Violation - Grade Penalty', 'Referred'))
);
GO

PRINT '03_Create_Integrity_Tables.sql: 9 integrity & review tables created.';
GO
