

USE MERSAD_DB;
GO

/* ---------------- 1) Reviewer (parent table) ---------------- */
INSERT INTO Reviewer (name) VALUES
 (N'Dr. Nadia El-Masry'),
 (N'Eng. Tamer Adel'),
 (N'Dr. Hend Mahmoud'),
 (N'Eng. Bassem Samir');

/* ---------------- 2) AcademicIntegrityCommittee (parent table) ---------------- */
INSERT INTO AcademicIntegrityCommittee (name) VALUES
 (N'Engineering & Computing Integrity Committee'),
 (N'Basic Sciences Integrity Committee'),
 (N'University Appeals Review Board');

/* ---------------- 3) ProctorAction (depends on AIEvent, Proctor) ----------------
   Explicit NULL used for warning_text on Observation/Escalation rows. */
INSERT INTO ProctorAction (event_id, proctor_id, action_type, action_time, warning_text) VALUES
 (1, 1, 'Warning',     '2026-11-05 10:25', N'Second face detected on webcam; please ensure you are alone in the room.'),
 (1, 1, 'Escalation',  '2026-11-05 10:32', NULL),
 (2, 2, 'Observation', '2026-11-05 10:40', NULL),
 (3, 2, 'Warning',     '2026-11-28 10:15', N'Mobile phone detected near desk; remove unauthorized devices immediately.'),
 (4, 3, 'Warning',     '2026-12-08 11:20', N'Another application window opened during the exam.'),
 (5, 1, 'Escalation',  '2026-12-03 10:18', N'Repeated voice detected; escalated for human review.'),
 (6, 3, 'Observation', '2026-12-10 12:45', NULL);

/* ---------------- 4) Review (depends on AIEvent 1:1, Reviewer) ----------------
   Each AIEvent is reviewed at most once (UQ_Review_Event).
   Event 2 is classified as 'No Issue', so no IntegrityCase is opened for it. */
INSERT INTO Review (event_id, reviewer_id, review_time, decision, review_notes) VALUES
 (1, 1, '2026-11-06 09:15', 'Suspected Misconduct', N'Second person visible behind candidate for 40 seconds; proctor escalated.'),
 (2, 2, '2026-11-06 11:00', 'No Issue',             N'Student leaned briefly to pick up a dropped pen; no unauthorized aid.'),
 (3, 1, '2026-11-29 09:00', 'Suspected Misconduct', N'Smartphone screen clearly visible in webcam frame.'),
 (4, 3, '2026-12-09 10:15', 'Minor Issue',          N'Background system update pop-up appeared briefly and was closed.'),
 (5, 4, '2026-12-04 13:10', 'Suspected Misconduct', N'Second voice answering questions audible on audio recording.'),
 (6, 2, '2026-12-11 09:45', 'Suspected Misconduct', N'Candidate left camera view for 4 minutes without permission.'),
 (7, 3, '2026-12-12 10:30', 'Suspected Misconduct', N'Unauthorized browser window opened mid-session.');

/* ---------------- 5) IntegrityCase (depends on Student, Exam, Review, Committee) ----------------
   Row 6 uses a column list omitting case_status so its DEFAULT ('Open') is applied. */
INSERT INTO IntegrityCase
 (student_id, exam_id, review_id, committee_id, case_status, opened_date, response_due_date, recording_deletion_date)
VALUES
 (3,  1, 1, 1, 'Closed',            '2026-11-06 10:00', '2026-11-13 23:59', '2026-12-01 00:00'),
 (9,  4, 3, 1, 'Decided',           '2026-11-29 09:30', '2026-12-06 23:59', NULL),
 (12, 6, 4, 1, 'Closed',            '2026-12-09 11:00', '2026-12-16 23:59', NULL),
 (6,  2, 5, 2, 'Under Review',      '2026-12-04 14:00', '2026-12-11 23:59', NULL),
 (15, 9, 6, 1, 'Awaiting Response', '2026-12-11 10:30', '2026-12-18 23:59', NULL);

INSERT INTO IntegrityCase
 (student_id, exam_id, review_id, committee_id, opened_date, response_due_date, recording_deletion_date)
VALUES
 (1,  1, 7, 3, '2026-12-12 11:30', '2026-12-19 23:59', NULL);

/* ---------------- 6) StudentResponse (1:1 with IntegrityCase) ----------------
   Cases 5 and 6 have no student response yet (Awaiting Response / Open). */
INSERT INTO StudentResponse (case_id, response_text, submitted_at) VALUES
 (1, N'My younger brother entered the room briefly to deliver water; I asked him to leave immediately.', '2026-11-08 16:20'),
 (2, N'My phone was on the desk face down and lit up from an incoming call; I did not use it.',       '2026-12-01 18:45'),
 (3, N'Windows Update opened automatically during the exam; I closed it right away.',                '2026-12-10 12:10'),
 (4, N'The noise came from the hallway outside my apartment; nobody was in the room with me.',        '2026-12-06 15:05');

/* ---------------- 7) Appeal (1:0..1 with IntegrityCase) ----------------
   Row 2 omits appeal_outcome so its DEFAULT ('Pending') is applied. */
INSERT INTO Appeal (case_id, appeal_date, appeal_reason, appeal_outcome) VALUES
 (1, '2026-11-20 10:00', N'Requesting reconsideration since the interruption lasted less than one minute.', 'Rejected');

INSERT INTO Appeal (case_id, appeal_date, appeal_reason) VALUES
 (2, '2026-12-09 14:30', N'Submitting call log screenshot showing I did not answer or unlock the phone.');

/* ---------------- 8) CaseNotification (1:N with IntegrityCase) ---------------- */
INSERT INTO CaseNotification (case_id, channel, sent_at, delivery_status) VALUES
 (1, 'Email',  '2026-11-06 10:05', 'Delivered'),
 (1, 'Portal', '2026-11-18 14:10', 'Delivered'),
 (2, 'Email',  '2026-11-29 09:35', 'Delivered'),
 (2, 'SMS',    '2026-12-08 15:35', 'Sent'),
 (3, 'Portal', '2026-12-09 11:05', 'Delivered'),
 (4, 'Email',  '2026-12-04 14:05', 'Failed'),
 (4, 'Portal', '2026-12-04 14:07', 'Delivered'),
 (5, 'Email',  '2026-12-11 10:35', 'Delivered'),
 (6, 'Portal', '2026-12-12 11:35', 'Sent');

/* ---------------- 9) CommitteeDecision (1:0..1 with IntegrityCase) ----------------
   Cases 4, 5, and 6 are still in progress and have no formal decision yet. */
INSERT INTO CommitteeDecision (case_id, decision_date, decision_outcome) VALUES
 (1, '2026-11-18 14:00', 'Violation - Warning'),
 (2, '2026-12-08 15:30', 'Violation - Grade Penalty'),
 (3, '2026-12-12 13:00', 'No Violation');
GO

/* ---------------- Verification (Lab 6 basic SELECT *) ---------------- */
SELECT * FROM Reviewer;
SELECT * FROM AcademicIntegrityCommittee;
SELECT * FROM ProctorAction;
SELECT * FROM Review;
SELECT * FROM IntegrityCase;
SELECT * FROM StudentResponse;
SELECT * FROM Appeal;
SELECT * FROM CaseNotification;
SELECT * FROM CommitteeDecision;
GO
