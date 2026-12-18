/* =====================================================================
   MERSAD - AI-Assisted Exam Proctoring with Human Review
   C-DE312 Introduction to Database Systems - Fall 2026 - Team 22
   File   : 01_Core_Sample_Data.sql
   Owner  : Member 1
   Purpose: Sample data for Member 1's tables, inserted parent-before-child:
            Instructor -> Course -> Student -> Exam -> ExamAllowedMaterial
            -> Accommodation -> ExamSession -> ExamSessionAccommodation
            -> ConsentRecord
   Notes for Member 2 / Member 3 (cross-module references):
     * IDs are inserted explicitly (IDENTITY_INSERT) so they are stable:
         Student 1-15, Instructor 1-6, Exam 1-10, ExamSession 1-24.
     * Completed sessions (end_time set): 1-18. They have varied durations
       for Q03. Sessions 19-21 are in progress / no end time.
       Sessions 22-24 belong to upcoming exams and have not started.
     * ExamSession.proctor_id is left NULL here; Member 2 sets it after
       inserting Proctor rows (see the UPDATE template at the end).
     * Exam 3 / Exam 5 / Exam 7 are suitable for testing-center bookings.
   Run after: 00 -> 01 -> 02 -> 03 -> 04 setup scripts.
   ===================================================================== */

USE MERSAD_DB;
GO

SET NOCOUNT ON;
BEGIN TRANSACTION;

/* ---------------- Instructor ---------------- */
SET IDENTITY_INSERT Instructor ON;
INSERT INTO Instructor (instructor_id, name) VALUES
 (1, N'Dr. Hany Abdelrahman'),
 (2, N'Dr. Mona El-Sayed'),
 (3, N'Dr. Karim Fathy'),
 (4, N'Dr. Salma Nabil'),
 (5, N'Dr. Omar Shawky'),
 (6, N'Dr. Rana Mostafa');
SET IDENTITY_INSERT Instructor OFF;

/* ---------------- Course ---------------- */
INSERT INTO Course (course_id, title) VALUES
 ('CDE312', N'Introduction to Database Systems'),
 ('CSW312', N'Introduction to Software Engineering'),
 ('CCS221', N'Design and Analysis of Algorithms'),
 ('CMA201', N'Linear Algebra'),
 ('CAI301', N'Machine Learning'),
 ('CNW241', N'Computer Networks');

/* ---------------- Student ---------------- */
SET IDENTITY_INSERT Student ON;
INSERT INTO Student (student_id, name, photo) VALUES
 (1,  N'Youssef Mahmoud',   N'photos/students/1.jpg'),
 (2,  N'Nour Hassan',       N'photos/students/2.jpg'),
 (3,  N'Ahmed Tarek',       N'photos/students/3.jpg'),
 (4,  N'Malak Ibrahim',     N'photos/students/4.jpg'),
 (5,  N'Mariam Adel',       N'photos/students/5.jpg'),
 (6,  N'Omar Khaled',       N'photos/students/6.jpg'),
 (7,  N'Farida Samir',      N'photos/students/7.jpg'),
 (8,  N'Hassan Wael',       N'photos/students/8.jpg'),
 (9,  N'Jana Mostafa',      N'photos/students/9.jpg'),
 (10, N'Ali Sherif',        N'photos/students/10.jpg'),
 (11, N'Habiba Ashraf',     N'photos/students/11.jpg'),
 (12, N'Mohamed Fouad',     N'photos/students/12.jpg'),
 (13, N'Salma Yasser',      NULL),
 (14, N'Kareem Essam',      N'photos/students/14.jpg'),
 (15, N'Laila Hamdy',       NULL);
SET IDENTITY_INSERT Student OFF;

/* ---------------- Exam ----------------
   BR-01: every exam above 30% uses proctoring level 2 or 3.          */
SET IDENTITY_INSERT Exam ON;
INSERT INTO Exam (exam_id, course_id, instructor_id, exam_date, duration_minutes, proctoring_level, grade_weight_percent) VALUES
 (1,  'CDE312', 1, '2026-11-05 10:00', 90,  2, 25.00),  -- DB midterm
 (2,  'CDE312', 1, '2026-12-03 10:00', 30,  1, 10.00),  -- DB quiz
 (3,  'CDE312', 1, '2026-12-21 10:00', 120, 3, 40.00),  -- DB final (upcoming)
 (4,  'CSW312', 2, '2026-11-28 10:00', 30,  1, 10.00),  -- SE quiz
 (5,  'CSW312', 2, '2026-12-23 13:00', 120, 2, 40.00),  -- SE final (upcoming)
 (6,  'CCS221', 3, '2026-12-08 11:00', 60,  2, 20.00),  -- Algorithms midterm
 (7,  'CCS221', 3, '2026-12-27 09:00', 150, 3, 50.00),  -- Algorithms final (upcoming)
 (8,  'CMA201', 4, '2026-11-20 09:00', 90,  2, 30.00),  -- Linear algebra midterm
 (9,  'CAI301', 5, '2026-12-10 12:00', 120, 3, 35.00),  -- ML project exam
 (10, 'CNW241', 6, '2026-12-11 14:00', 20,  1, 5.00);   -- Networks quiz
SET IDENTITY_INSERT Exam OFF;

/* ---------------- ExamAllowedMaterial (multivalued Exam.allowed_materials) ---------------- */
INSERT INTO ExamAllowedMaterial (exam_id, material_name) VALUES
 (1, N'One A4 formula sheet'),
 (1, N'Basic calculator'),
 (2, N'Closed book'),
 (3, N'One A4 formula sheet'),
 (3, N'Basic calculator'),
 (3, N'Blank scratch paper'),
 (4, N'Closed book'),
 (5, N'Course textbook (printed)'),
 (5, N'Blank scratch paper'),
 (6, N'Blank scratch paper'),
 (7, N'Two A4 cheat sheets'),
 (7, N'Blank scratch paper'),
 (8, N'Scientific calculator'),
 (8, N'Formula booklet'),
 (9, N'Python documentation (offline)'),
 (9, N'Lecture notes (PDF)'),
 (10, N'Closed book');

/* ---------------- Accommodation (Has_Accommodation) ---------------- */
SET IDENTITY_INSERT Accommodation ON;
INSERT INTO Accommodation (accommodation_id, student_id, accommodation_type, adjustment_value, approval_status) VALUES
 (1, 4,  'Extra Time',    30,   'Approved'),
 (2, 4,  'Rest Breaks',   10,   'Approved'),
 (3, 7,  'Screen Reader', NULL, 'Approved'),
 (4, 11, 'Extra Time',    15,   'Approved'),
 (5, 13, 'Large Print',   NULL, 'Pending'),
 (6, 9,  'Separate Room', NULL, 'Rejected');
SET IDENTITY_INSERT Accommodation OFF;

/* ---------------- ExamSession (Participates_In, Has_Session) ----------------
   1-18  completed (start and end set, varied durations for Q03)
   19-21 started, no end time yet (in progress / abandoned)
   22-24 upcoming exams, not started                                        */
SET IDENTITY_INSERT ExamSession ON;
INSERT INTO ExamSession (session_id, student_id, exam_id, start_time, end_time, identity_check_result) VALUES
 -- Exam 1: DB midterm (90 min)
 (1,  1,  1, '2026-11-05 10:01', '2026-11-05 11:25', 'Verified'),
 (2,  2,  1, '2026-11-05 10:00', '2026-11-05 11:02', 'Verified'),
 (3,  3,  1, '2026-11-05 10:04', '2026-11-05 11:33', 'Manual Review'),
 (4,  4,  1, '2026-11-05 10:00', '2026-11-05 11:58', 'Verified'),   -- +30 extra time
 (5,  5,  1, '2026-11-05 10:02', '2026-11-05 10:49', 'Verified'),
 -- Exam 2: DB quiz (30 min)
 (6,  1,  2, '2026-12-03 10:00', '2026-12-03 10:27', 'Verified'),
 (7,  6,  2, '2026-12-03 10:03', '2026-12-03 10:31', 'Verified'),
 (8,  7,  2, '2026-12-03 10:01', '2026-12-03 10:22', 'Verified'),
 -- Exam 4: SE quiz (30 min)
 (9,  8,  4, '2026-11-28 10:00', '2026-11-28 10:29', 'Verified'),
 (10, 9,  4, '2026-11-28 10:06', '2026-11-28 10:30', 'Failed'),
 -- Exam 6: Algorithms midterm (60 min)
 (11, 10, 6, '2026-12-08 11:00', '2026-12-08 11:58', 'Verified'),
 (12, 11, 6, '2026-12-08 11:00', '2026-12-08 12:13', 'Verified'),  -- +15 extra time
 (13, 12, 6, '2026-12-08 11:02', '2026-12-08 11:41', 'Manual Review'),
 -- Exam 8: Linear algebra midterm (90 min)
 (14, 2,  8, '2026-11-20 09:00', '2026-11-20 10:26', 'Verified'),
 (15, 14, 8, '2026-11-20 09:05', '2026-11-20 10:12', 'Verified'),
 -- Exam 9: ML (120 min)
 (16, 3,  9, '2026-12-10 12:00', '2026-12-10 13:55', 'Verified'),
 (17, 15, 9, '2026-12-10 12:01', '2026-12-10 13:20', 'Verified'),
 -- Exam 10: Networks quiz (20 min)
 (18, 5, 10, '2026-12-11 14:00', '2026-12-11 14:18', 'Verified'),
 -- started but not finished
 (19, 6, 10, '2026-12-11 14:02', NULL, 'Verified'),
 (20, 13, 9, '2026-12-10 12:10', NULL, 'Manual Review'),
 (21, 8,  6, '2026-12-08 11:15', NULL, 'Failed'),
 -- upcoming exams, not started yet
 (22, 1,  3, NULL, NULL, 'Pending'),
 (23, 4,  3, NULL, NULL, 'Pending'),
 (24, 7,  5, NULL, NULL, 'Pending');
SET IDENTITY_INSERT ExamSession OFF;

/* ---------------- ExamSessionAccommodation (Applies_To, M:N) ---------------- */
INSERT INTO ExamSessionAccommodation (session_id, accommodation_id) VALUES
 (4,  1),   -- Malak, extra time on DB midterm
 (4,  2),   -- Malak, rest breaks on DB midterm
 (23, 1),   -- Malak, extra time on DB final (upcoming)
 (8,  3),   -- Farida, screen reader on DB quiz
 (24, 3),   -- Farida, screen reader on SE final (upcoming)
 (12, 4);   -- Habiba, extra time on Algorithms midterm

/* ---------------- ConsentRecord (Has_Consent) ---------------- */
SET IDENTITY_INSERT ConsentRecord ON;
INSERT INTO ConsentRecord (consent_id, session_id, consent_datetime, consent_status, notice_version, data_scope) VALUES
 (1,  1,  '2026-11-05 09:52', 'Given',    'v1.0', N'Screen + webcam recording'),
 (2,  2,  '2026-11-05 09:55', 'Given',    'v1.0', N'Screen + webcam recording'),
 (3,  3,  '2026-11-05 09:58', 'Given',    'v1.0', N'Screen + webcam recording'),
 (4,  4,  '2026-11-05 09:50', 'Given',    'v1.0', N'Screen + webcam recording'),
 (5,  5,  '2026-11-05 09:57', 'Given',    'v1.0', N'Screen + webcam recording'),
 (6,  6,  '2026-12-03 09:55', 'Given',    'v1.1', N'Screen recording only'),
 (7,  7,  '2026-12-03 09:59', 'Given',    'v1.1', N'Screen recording only'),
 (8,  8,  '2026-12-03 09:54', 'Given',    'v1.1', N'Screen recording only'),
 (9,  9,  '2026-11-28 09:56', 'Given',    'v1.0', N'Screen recording only'),
 (10, 10, '2026-11-28 10:01', 'Given',    'v1.0', N'Screen recording only'),
 (11, 11, '2026-12-08 10:52', 'Given',    'v1.1', N'Screen + webcam recording'),
 (12, 12, '2026-12-08 10:50', 'Given',    'v1.1', N'Screen + webcam recording'),
 (13, 13, '2026-12-08 10:58', 'Given',    'v1.1', N'Screen + webcam recording'),
 (14, 14, '2026-11-20 08:55', 'Given',    'v1.0', N'Screen + webcam recording'),
 (15, 15, '2026-11-20 09:01', 'Given',    'v1.0', N'Screen + webcam recording'),
 (16, 16, '2026-12-10 11:50', 'Given',    'v1.1', N'Screen + webcam + room scan + audio'),
 (17, 17, '2026-12-10 11:55', 'Given',    'v1.1', N'Screen + webcam + room scan + audio'),
 (18, 18, '2026-12-11 13:56', 'Given',    'v1.1', N'Screen recording only'),
 (19, 19, '2026-12-11 13:59', 'Given',    'v1.1', N'Screen recording only'),
 (20, 20, '2026-12-10 12:05', 'Given',    'v1.1', N'Screen + webcam + room scan + audio'),
 (21, 21, '2026-12-08 11:10', 'Given',    'v1.1', N'Screen + webcam recording'),
 (22, 20, '2026-12-10 12:40', 'Withdrawn','v1.2', N'Screen + webcam + room scan + audio'),
 (23, 22, '2026-12-13 18:20', 'Declined', 'v1.2', N'Screen + webcam + room scan + audio');
SET IDENTITY_INSERT ConsentRecord OFF;

COMMIT TRANSACTION;
GO

/* ---------------- Row-count check ---------------- */
SELECT 'Instructor' AS table_name, COUNT(*) AS row_count FROM Instructor
UNION ALL SELECT 'Course', COUNT(*) FROM Course
UNION ALL SELECT 'Student', COUNT(*) FROM Student
UNION ALL SELECT 'Exam', COUNT(*) FROM Exam
UNION ALL SELECT 'ExamAllowedMaterial', COUNT(*) FROM ExamAllowedMaterial
UNION ALL SELECT 'Accommodation', COUNT(*) FROM Accommodation
UNION ALL SELECT 'ExamSession', COUNT(*) FROM ExamSession
UNION ALL SELECT 'ExamSessionAccommodation', COUNT(*) FROM ExamSessionAccommodation
UNION ALL SELECT 'ConsentRecord', COUNT(*) FROM ConsentRecord;
GO

/* ---------------- Template for Member 2 (run in 02_Monitoring_Sample_Data.sql
   after Proctor rows exist) - assigns a proctor to each session:
   UPDATE ExamSession SET proctor_id = 1 WHERE session_id IN (1,2,3,4,5);
   ---------------------------------------------------------------------------- */
