USE MersadDB;
GO


SET NOCOUNT ON;
BEGIN TRANSACTION;


SET IDENTITY_INSERT Instructor ON;
INSERT INTO Instructor (instructor_id, name) VALUES
 (1, N'Dr. Hany Abdelrahman'),
 (2, N'Dr. Mona El-Sayed'),
 (3, N'Dr. Karim Fathy'),
 (4, N'Dr. Salma Nabil'),
 (5, N'Dr. Omar Shawky'),
 (6, N'Dr. Rana Mostafa');
SET IDENTITY_INSERT Instructor OFF;


INSERT INTO Course (course_id, title) VALUES
 ('CDE312', N'Introduction to Database Systems'),
 ('CSW312', N'Introduction to Software Engineering'),
 ('CCS221', N'Design and Analysis of Algorithms'),
 ('CMA201', N'Linear Algebra'),
 ('CAI301', N'Machine Learning'),
 ('CNW241', N'Computer Networks');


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


SET IDENTITY_INSERT Exam ON;
INSERT INTO Exam (exam_id, course_id, instructor_id, exam_date, duration_minutes, proctoring_level, grade_weight_percent) VALUES
 (1,  'CDE312', 1, '2026-11-05 10:00', 90,  2, 25.00),
 (2,  'CDE312', 1, '2026-12-03 10:00', 30,  1, 10.00),
 (3,  'CDE312', 1, '2026-12-21 10:00', 120, 3, 40.00),
 (4,  'CSW312', 2, '2026-11-28 10:00', 30,  1, 10.00),
 (5,  'CSW312', 2, '2026-12-23 13:00', 120, 2, 40.00),
 (6,  'CCS221', 3, '2026-12-08 11:00', 60,  2, 20.00),
 (7,  'CCS221', 3, '2026-12-27 09:00', 150, 3, 50.00),
 (8,  'CMA201', 4, '2026-11-20 09:00', 90,  2, 30.00),
 (9,  'CAI301', 5, '2026-12-10 12:00', 120, 3, 35.00),
 (10, 'CNW241', 6, '2026-12-11 14:00', 20,  1, 5.00);
SET IDENTITY_INSERT Exam OFF;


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


SET IDENTITY_INSERT Accommodation ON;
INSERT INTO Accommodation (accommodation_id, student_id, accommodation_type, adjustment_value, approval_status) VALUES
 (1, 4,  'Extra Time',    30,   'Approved'),
 (2, 4,  'Rest Breaks',   10,   'Approved'),
 (3, 7,  'Screen Reader', NULL, 'Approved'),
 (4, 11, 'Extra Time',    15,   'Approved'),
 (5, 13, 'Large Print',   NULL, 'Pending'),
 (6, 9,  'Separate Room', NULL, 'Rejected');
SET IDENTITY_INSERT Accommodation OFF;


INSERT INTO Proctor (name) VALUES
 (N'Ahmed Ragab'),
 (N'Dina Hosny'),
 (N'Mostafa Ezzat'),
 (N'Yasmin Lotfy'),
 (N'Tamer Galal'),
 (N'Heba Mansour');


SET IDENTITY_INSERT ExamSession ON;
INSERT INTO ExamSession (session_id, student_id, exam_id, proctor_id, start_time, end_time, identity_check_result) VALUES

 (1,  1,  1, 1, '2026-11-05 10:01', '2026-11-05 11:25', 'Verified'),
 (2,  2,  1, 1, '2026-11-05 10:00', '2026-11-05 11:02', 'Verified'),
 (3,  3,  1, 1, '2026-11-05 10:04', '2026-11-05 11:33', 'Manual Review'),
 (4,  4,  1, 1, '2026-11-05 10:00', '2026-11-05 11:58', 'Verified'),
 (5,  5,  1, 1, '2026-11-05 10:02', '2026-11-05 10:49', 'Verified'),

 (6,  1,  2, 2, '2026-12-03 10:00', '2026-12-03 10:27', 'Verified'),
 (7,  6,  2, 2, '2026-12-03 10:03', '2026-12-03 10:31', 'Verified'),
 (8,  7,  2, 2, '2026-12-03 10:01', '2026-12-03 10:22', 'Verified'),

 (9,  8,  4, 3, '2026-11-28 10:00', '2026-11-28 10:29', 'Verified'),
 (10, 9,  4, 3, '2026-11-28 10:06', '2026-11-28 10:30', 'Failed'),

 (11, 10, 6, 4, '2026-12-08 11:00', '2026-12-08 11:58', 'Verified'),
 (12, 11, 6, 4, '2026-12-08 11:00', '2026-12-08 12:13', 'Verified'),
 (13, 12, 6, 4, '2026-12-08 11:02', '2026-12-08 11:41', 'Manual Review'),

 (14, 2,  8, 5, '2026-11-20 09:00', '2026-11-20 10:26', 'Verified'),
 (15, 14, 8, 5, '2026-11-20 09:05', '2026-11-20 10:12', 'Verified'),

 (16, 3,  9, 6, '2026-12-10 12:00', '2026-12-10 13:55', 'Verified'),
 (17, 15, 9, 6, '2026-12-10 12:01', '2026-12-10 13:20', 'Verified'),

 (18, 5, 10, 2, '2026-12-11 14:00', '2026-12-11 14:18', 'Verified'),

 (19, 6, 10, 2, '2026-12-11 14:02', NULL, 'Verified'),
 (20, 13, 9, 6, '2026-12-10 12:10', NULL, 'Manual Review'),
 (21, 8,  6, 4, '2026-12-08 11:15', NULL, 'Failed'),

 (22, 1,  3, NULL, NULL, NULL, 'Pending'),
 (23, 4,  3, NULL, NULL, NULL, 'Pending'),
 (24, 7,  5, NULL, NULL, NULL, 'Pending');
SET IDENTITY_INSERT ExamSession OFF;


INSERT INTO ExamSessionAccommodation (session_id, accommodation_id) VALUES
 (4,  1),
 (4,  2),
 (23, 1),
 (8,  3),
 (24, 3),
 (12, 4);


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


INSERT INTO TestingCenter (name, location) VALUES
 (N'Main Campus Testing Center', N'Building A, Ground Floor'),
 (N'Engineering Testing Lab', N'Building C, Room 204'),
 (N'Library Assessment Hall', N'Central Library, Level 2'),
 (N'Accessibility Testing Room', N'Student Services Building, Room 110');


INSERT INTO TestingCenterBooking (student_id, exam_id, center_id, booking_time, booking_status, seat_number) VALUES
 (1, 3, 1, '2026-12-14 09:10', 'Confirmed', 'A-01'),
 (4, 3, 4, '2026-12-14 11:30', 'Confirmed', 'R-01'),
 (2, 3, 1, '2026-12-15 08:45', 'Confirmed', 'A-02'),
 (3, 3, 2, '2026-12-15 13:20', 'Pending', 'C-05'),
 (7, 5, 4, '2026-12-16 10:00', 'Confirmed', 'R-02'),
 (8, 5, 1, '2026-12-16 12:15', 'Confirmed', 'A-01'),
 (9, 5, 1, '2026-12-16 12:40', 'Cancelled', 'A-02'),
 (10, 5, 3, '2026-12-17 09:05', 'Pending', 'L-10'),
 (11, 7, 4, '2026-12-17 14:30', 'Confirmed', 'R-01'),
 (12, 7, 2, '2026-12-17 15:00', 'Confirmed', 'C-01'),
 (14, 7, 2, '2026-12-18 08:20', 'Pending', 'C-02'),
 (10, 6, 1, '2026-12-05 10:00', 'Attended', 'A-03'),
 (11, 6, 4, '2026-12-05 10:30', 'Attended', 'R-01'),
 (2, 8, 3, '2026-11-17 09:00', 'Attended', 'L-01'),
 (15, 9, 2, '2026-12-07 16:00', 'Cancelled', 'C-03');


INSERT INTO SystemCheck (session_id, check_time, camera_status, microphone_status, browser_status, network_status, overall_result) VALUES
 (3, '2026-11-05 09:49', 'Pass', 'Pass', 'Pass', 'Weak', 'Warning'),
 (2, '2026-11-05 09:52', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (4, '2026-11-05 09:52', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (1, '2026-11-05 09:53', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (5, '2026-11-05 09:54', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (3, '2026-11-05 09:57', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (14, '2026-11-20 08:52', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (15, '2026-11-20 08:57', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (10, '2026-11-28 09:51', 'Fail', 'Pass', 'Pass', 'Pass', 'Fail'),
 (9, '2026-11-28 09:52', 'N/A', 'Pass', 'Pass', 'Pass', 'Warning'),
 (10, '2026-11-28 09:59', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (6, '2026-12-03 09:52', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (8, '2026-12-03 09:53', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (7, '2026-12-03 09:55', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (11, '2026-12-08 10:52', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (12, '2026-12-08 10:52', 'Pass', 'Pass', 'Pass', 'Weak', 'Warning'),
 (13, '2026-12-08 10:54', 'Pass', 'N/A', 'Pass', 'Pass', 'Warning'),
 (21, '2026-12-08 11:00', 'Pass', 'Pass', 'Fail', 'Pass', 'Fail'),
 (21, '2026-12-08 11:08', 'Pass', 'Pass', 'Pass', 'Weak', 'Warning'),
 (16, '2026-12-10 11:52', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (17, '2026-12-10 11:53', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (20, '2026-12-10 12:02', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (18, '2026-12-11 13:52', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (19, '2026-12-11 13:54', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (22, '2026-12-20 18:00', 'Pass', 'Pass', 'Pass', 'Pass', 'Pass'),
 (24, '2026-12-22 19:30', 'Pass', 'Fail', 'Pass', 'Weak', 'Fail');


INSERT INTO IdentityVerification (session_id, proctor_id, method, verification_time, outcome, failure_reason) VALUES
 (1, NULL, 'Automated', '2026-11-05 09:58', 'Verified', NULL),
 (2, NULL, 'Automated', '2026-11-05 09:57', 'Verified', NULL),
 (3, NULL, 'Automated', '2026-11-05 10:01', 'Failed', N'Face did not match ID photo'),
 (3, 1, 'Manual', '2026-11-05 10:03', 'Verified', NULL),
 (4, NULL, 'Automated', '2026-11-05 09:57', 'Verified', NULL),
 (5, NULL, 'Automated', '2026-11-05 09:59', 'Verified', NULL),
 (6, NULL, 'Automated', '2026-12-03 09:57', 'Verified', NULL),
 (7, NULL, 'Automated', '2026-12-03 10:00', 'Verified', NULL),
 (8, NULL, 'Automated', '2026-12-03 09:58', 'Verified', NULL),
 (9, NULL, 'Automated', '2026-11-28 09:57', 'Verified', NULL),
 (10, NULL, 'Automated', '2026-11-28 10:03', 'Failed', N'ID card not readable'),
 (10, 3, 'Manual', '2026-11-28 10:05', 'Failed', N'Person on camera does not match ID card'),
 (11, NULL, 'Automated', '2026-12-08 10:57', 'Verified', NULL),
 (12, NULL, 'Automated', '2026-12-08 10:57', 'Verified', NULL),
 (13, NULL, 'Automated', '2026-12-08 10:59', 'Failed', N'Face did not match ID photo'),
 (13, 4, 'Manual', '2026-12-08 11:01', 'Verified', NULL),
 (14, NULL, 'Automated', '2026-11-20 08:57', 'Verified', NULL),
 (15, NULL, 'Automated', '2026-11-20 09:02', 'Verified', NULL),
 (16, NULL, 'Automated', '2026-12-10 11:57', 'Verified', NULL),
 (17, NULL, 'Automated', '2026-12-10 11:58', 'Verified', NULL),
 (18, NULL, 'Automated', '2026-12-11 13:57', 'Verified', NULL),
 (19, NULL, 'Automated', '2026-12-11 13:59', 'Verified', NULL),
 (20, NULL, 'Automated', '2026-12-10 12:07', 'Failed', N'Face did not match ID photo'),
 (21, NULL, 'Automated', '2026-12-08 11:12', 'Failed', N'ID card not readable'),
 (21, 4, 'Manual', '2026-12-08 11:14', 'Failed', N'Person on camera does not match ID card');


INSERT INTO Disconnection (session_id, instructor_id, disconnect_time, reconnect_time) VALUES
 (1, NULL, '2026-11-05 10:21', '2026-11-05 10:24'),
 (3, 1, '2026-11-05 10:39', '2026-11-05 10:53'),
 (4, NULL, '2026-11-05 10:50', '2026-11-05 10:52'),
 (9, NULL, '2026-11-28 10:12', '2026-11-28 10:13'),
 (11, NULL, '2026-12-08 11:40', '2026-12-08 11:46'),
 (12, 3, '2026-12-08 11:30', '2026-12-08 11:48'),
 (13, NULL, '2026-12-08 11:17', '2026-12-08 11:21'),
 (16, 5, '2026-12-10 13:00', '2026-12-10 13:11'),
 (16, NULL, '2026-12-10 13:30', '2026-12-10 13:32'),
 (17, NULL, '2026-12-10 12:26', '2026-12-10 12:31'),
 (19, NULL, '2026-12-11 14:10', NULL),
 (21, NULL, '2026-12-08 11:25', NULL);


INSERT INTO Recording (session_id, recording_type, file_reference, created_at, encryption_status, retention_status) VALUES
 (1, 'Screen', N'recordings/session_1/screen.mp4', '2026-11-05 10:01', 'Encrypted', 'Retained'),
 (1, 'Webcam', N'recordings/session_1/webcam.mp4', '2026-11-05 10:01', 'Encrypted', 'Retained'),
 (2, 'Screen', N'recordings/session_2/screen.mp4', '2026-11-05 10:00', 'Encrypted', 'Deleted'),
 (2, 'Webcam', N'recordings/session_2/webcam.mp4', '2026-11-05 10:00', 'Encrypted', 'Deleted'),
 (3, 'Screen', N'recordings/session_3/screen.mp4', '2026-11-05 10:04', 'Encrypted', 'Retained'),
 (3, 'Webcam', N'recordings/session_3/webcam.mp4', '2026-11-05 10:04', 'Encrypted', 'Retained'),
 (4, 'Screen', N'recordings/session_4/screen.mp4', '2026-11-05 10:00', 'Encrypted', 'Deleted'),
 (4, 'Webcam', N'recordings/session_4/webcam.mp4', '2026-11-05 10:00', 'Encrypted', 'Deleted'),
 (5, 'Screen', N'recordings/session_5/screen.mp4', '2026-11-05 10:02', 'Encrypted', 'Deleted'),
 (5, 'Webcam', N'recordings/session_5/webcam.mp4', '2026-11-05 10:02', 'Encrypted', 'Deleted'),
 (6, 'Screen', N'recordings/session_6/screen.mp4', '2026-12-03 10:00', 'Encrypted', 'Scheduled'),
 (7, 'Screen', N'recordings/session_7/screen.mp4', '2026-12-03 10:03', 'Encrypted', 'Scheduled'),
 (8, 'Screen', N'recordings/session_8/screen.mp4', '2026-12-03 10:01', 'Encrypted', 'Scheduled'),
 (9, 'Screen', N'recordings/session_9/screen.mp4', '2026-11-28 10:00', 'Encrypted', 'Deleted'),
 (10, 'Screen', N'recordings/session_10/screen.mp4', '2026-11-28 10:06', 'Encrypted', 'Deleted'),
 (11, 'Screen', N'recordings/session_11/screen.mp4', '2026-12-08 11:00', 'Encrypted', 'Scheduled'),
 (11, 'Webcam', N'recordings/session_11/webcam.mp4', '2026-12-08 11:00', 'Encrypted', 'Scheduled'),
 (12, 'Screen', N'recordings/session_12/screen.mp4', '2026-12-08 11:00', 'Encrypted', 'Scheduled'),
 (12, 'Webcam', N'recordings/session_12/webcam.mp4', '2026-12-08 11:00', 'Encrypted', 'Scheduled'),
 (13, 'Screen', N'recordings/session_13/screen.mp4', '2026-12-08 11:02', 'Encrypted', 'Retained'),
 (13, 'Webcam', N'recordings/session_13/webcam.mp4', '2026-12-08 11:02', 'Encrypted', 'Retained'),
 (14, 'Screen', N'recordings/session_14/screen.mp4', '2026-11-20 09:00', 'Encrypted', 'Deleted'),
 (14, 'Webcam', N'recordings/session_14/webcam.mp4', '2026-11-20 09:00', 'Encrypted', 'Deleted'),
 (15, 'Screen', N'recordings/session_15/screen.mp4', '2026-11-20 09:05', 'Encrypted', 'Deleted'),
 (15, 'Webcam', N'recordings/session_15/webcam.mp4', '2026-11-20 09:05', 'Encrypted', 'Deleted'),
 (16, 'Screen', N'recordings/session_16/screen.mp4', '2026-12-10 12:00', 'Encrypted', 'Retained'),
 (16, 'Webcam', N'recordings/session_16/webcam.mp4', '2026-12-10 12:00', 'Encrypted', 'Retained'),
 (16, 'Room Scan', N'recordings/session_16/room_scan.mp4', '2026-12-10 12:00', 'Encrypted', 'Retained'),
 (16, 'Audio', N'recordings/session_16/audio.mp4', '2026-12-10 12:00', 'Encrypted', 'Retained'),
 (17, 'Screen', N'recordings/session_17/screen.mp4', '2026-12-10 12:01', 'Encrypted', 'Retained'),
 (17, 'Webcam', N'recordings/session_17/webcam.mp4', '2026-12-10 12:01', 'Encrypted', 'Retained'),
 (17, 'Room Scan', N'recordings/session_17/room_scan.mp4', '2026-12-10 12:01', 'Encrypted', 'Retained'),
 (17, 'Audio', N'recordings/session_17/audio.mp4', '2026-12-10 12:01', 'Encrypted', 'Retained'),
 (18, 'Screen', N'recordings/session_18/screen.mp4', '2026-12-11 14:00', 'Encrypted', 'Scheduled'),
 (19, 'Screen', N'recordings/session_19/screen.mp4', '2026-12-11 14:02', 'Encrypted', 'Retained'),
 (20, 'Screen', N'recordings/session_20/screen.mp4', '2026-12-10 12:10', 'Encrypted', 'Retained'),
 (20, 'Webcam', N'recordings/session_20/webcam.mp4', '2026-12-10 12:10', 'Encrypted', 'Retained'),
 (20, 'Room Scan', N'recordings/session_20/room_scan.mp4', '2026-12-10 12:10', 'Encrypted', 'Retained'),
 (20, 'Audio', N'recordings/session_20/audio.mp4', '2026-12-10 12:10', 'Encrypted', 'Retained'),
 (21, 'Screen', N'recordings/session_21/screen.mp4', '2026-12-08 11:15', 'Encrypted', 'Retained'),
 (21, 'Webcam', N'recordings/session_21/webcam.mp4', '2026-12-08 11:15', 'Encrypted', 'Retained');


INSERT INTO AIEvent (session_id, recording_id, event_type, event_time, severity_score) VALUES
 (1, 2, 'Phone Detected', '2026-11-05 10:31', 8.50),
 (1, 1, 'Other Window', '2026-11-05 10:51', 4.00),
 (2, 3, 'Other Window', '2026-11-05 10:20', 1.50),
 (3, 6, 'Second Face', '2026-11-05 10:24', 9.10),
 (3, 6, 'Left Camera View', '2026-11-05 11:04', 3.50),
 (5, 10, 'Left Camera View', '2026-11-05 10:17', 2.00),
 (9, 14, 'Other Window', '2026-11-28 10:14', 5.00),
 (11, 16, 'Other Window', '2026-12-08 11:25', 6.50),
 (12, 19, 'Left Camera View', '2026-12-08 11:45', 3.00),
 (13, 21, 'Phone Detected', '2026-12-08 11:12', 7.80),
 (13, 21, 'Second Face', '2026-12-08 11:37', 8.90),
 (14, 23, 'Left Camera View', '2026-11-20 09:40', 4.50),
 (16, 29, 'Voice Detected', '2026-12-10 12:30', 6.00),
 (17, 31, 'Phone Detected', '2026-12-10 12:41', 9.40),
 (20, 37, 'Second Face', '2026-12-10 12:25', 8.00),
 (20, 36, 'Other Window', '2026-12-10 12:32', 7.20),
 (19, 35, 'Other Window', '2026-12-11 14:07', 2.50);


 INSERT INTO ProctorAction (event_id, proctor_id, action_type, action_time, warning_text) VALUES
 (1, 1, 'Warning', '2026-11-05 10:32', N'Please put your phone away from your desk.'),
 (1, 1, 'Escalation', '2026-11-05 10:32', N'Escalated to reviewer for follow-up'),
 (2, 1, 'Observation', '2026-11-05 10:53', NULL),
 (4, 1, 'Warning', '2026-11-05 10:25', N'Only you may be in the room during the exam.'),
 (4, 1, 'Escalation', '2026-11-05 10:25', N'Escalated to reviewer for follow-up'),
 (5, 1, 'Observation', '2026-11-05 11:06', NULL),
 (7, 3, 'Warning', '2026-11-28 10:15', N'Please close all other windows and applications.'),
 (8, 4, 'Warning', '2026-12-08 11:26', N'Please close all other windows and applications.'),
 (9, 4, 'Observation', '2026-12-08 11:47', NULL),
 (10, 4, 'Warning', '2026-12-08 11:13', N'Please put your phone away from your desk.'),
 (11, 4, 'Warning', '2026-12-08 11:38', N'Only you may be in the room during the exam.'),
 (11, 4, 'Escalation', '2026-12-08 11:38', N'Escalated to reviewer for follow-up'),
 (12, 5, 'Observation', '2026-11-20 09:42', NULL),
 (13, 6, 'Warning', '2026-12-10 12:31', N'Please stay silent during the exam.'),
 (14, 6, 'Warning', '2026-12-10 12:42', N'Please put your phone away from your desk.'),
 (14, 6, 'Escalation', '2026-12-10 12:42', N'Escalated to reviewer for follow-up'),
 (15, 6, 'Warning', '2026-12-10 12:26', N'Only you may be in the room during the exam.'),
 (15, 6, 'Escalation', '2026-12-10 12:26', N'Escalated to reviewer for follow-up'),
 (16, 6, 'Warning', '2026-12-10 12:33', N'Please close all other windows and applications.');


INSERT INTO Reviewer (name) VALUES
 (N'Dr. Amira Saleh'),
 (N'Dr. Sherif Kamel'),
 (N'Eng. Noha Fawzy'),
 (N'Eng. Waleed Hamed');


INSERT INTO Review (event_id, reviewer_id, review_time, decision, review_notes) VALUES
 (1, 2, '2026-11-06 12:25', 'Suspected Misconduct', N'Phone clearly visible in the student''s hand for about two minutes.'),
 (2, 3, '2026-11-06 12:25', 'Minor Issue', N'Student opened a second browser tab briefly; no exam content found.'),
 (3, 4, '2026-11-06 12:02', 'No Issue', N'Window switch lasted under 10 seconds; false alarm.'),
 (4, 1, '2026-11-06 12:33', 'Suspected Misconduct', N'A second person is seen speaking to the student.'),
 (5, 2, '2026-11-06 12:33', 'No Issue', N'Student adjusted the camera; still in view.'),
 (6, 3, '2026-11-06 11:49', 'No Issue', NULL),
 (7, 4, '2026-11-29 11:29', 'Minor Issue', N'Student opened a calculator app during a closed-book exam.'),
 (8, 1, '2026-12-09 12:58', 'Minor Issue', N'Student switched to a notes window for about one minute.'),
 (9, 2, '2026-12-09 13:13', 'No Issue', NULL),
 (10, 3, '2026-12-09 12:41', 'Suspected Misconduct', N'Phone visible on the desk next to the keyboard.'),
 (11, 4, '2026-12-09 12:41', 'No Issue', N'Second face is a poster on the wall behind the student.'),
 (12, 1, '2026-11-21 11:26', 'No Issue', N'Student looked down to write on scratch paper.'),
 (13, 2, '2026-12-11 14:55', 'Suspected Misconduct', N'Audio shows someone reading answers aloud.'),
 (14, 3, '2026-12-11 14:20', 'Suspected Misconduct', N'Student typed while looking at a phone screen.'),
 (17, 2, '2026-12-12 15:02', 'No Issue', NULL);


INSERT INTO AcademicIntegrityCommittee (name) VALUES
 (N'Faculty of Engineering Integrity Committee'),
 (N'University Academic Integrity Board');


INSERT INTO IntegrityCase (student_id, exam_id, review_id, committee_id, case_status, opened_date, response_due_date, recording_deletion_date) VALUES
 (1, 1, 1, 1, 'Closed', '2026-11-07 10:00', '2026-11-14 10:00', '2026-12-20 00:00'),
 (3, 1, 4, 1, 'Decided', '2026-11-07 11:00', '2026-11-14 11:00', NULL),
 (12, 6, 10, 2, 'Under Review', '2026-12-10 09:00', '2026-12-17 09:00', NULL),
 (3, 9, 13, 1, 'Closed', '2026-12-11 10:00', '2026-12-18 10:00', '2027-01-15 00:00'),
 (15, 9, 14, 2, 'Awaiting Response', '2026-12-12 12:00', '2026-12-19 12:00', NULL);


INSERT INTO StudentResponse (case_id, response_text, submitted_at) VALUES
 (1, N'The phone rang and I picked it up only to silence it. I did not use it for the exam.', '2026-11-10 18:30'),
 (2, N'My brother entered the room by mistake and asked me a question unrelated to the exam.', '2026-11-12 20:15'),
 (3, N'The phone was on the desk because I use it as my second-factor login device. I did not look at it during the exam.', '2026-12-15 17:45'),
 (4, N'I was reading the question aloud to myself; nobody else was in the room.', '2026-12-13 14:00');


INSERT INTO Appeal (case_id, appeal_date, appeal_reason, appeal_outcome) VALUES
 (2, '2026-11-28 10:00', N'The penalty is too strong for a short interruption by a family member that I did not invite.', 'Pending'),
 (4, '2026-12-16 09:30', N'The audio was my own voice; I ask the committee to review the full recording.', 'Rejected');


INSERT INTO CaseNotification (case_id, channel, sent_at, delivery_status) VALUES
 (1, 'Email', '2026-11-07 10:05', 'Delivered'),
 (1, 'Portal', '2026-11-07 10:05', 'Delivered'),
 (2, 'Email', '2026-11-07 11:05', 'Delivered'),
 (2, 'Portal', '2026-11-07 11:05', 'Delivered'),
 (2, 'SMS', '2026-11-07 11:10', 'Failed'),
 (1, 'Email', '2026-11-20 12:00', 'Delivered'),
 (2, 'Email', '2026-11-25 12:00', 'Delivered'),
 (3, 'Email', '2026-12-10 09:05', 'Delivered'),
 (3, 'Portal', '2026-12-10 09:05', 'Delivered'),
 (4, 'Email', '2026-12-11 10:05', 'Delivered'),
 (4, 'Portal', '2026-12-11 10:05', 'Delivered'),
 (5, 'Email', '2026-12-12 12:05', 'Delivered'),
 (5, 'Portal', '2026-12-12 12:05', 'Delivered'),
 (4, 'Email', '2026-12-15 15:00', 'Delivered'),
 (5, 'SMS', '2026-12-17 09:00', 'Sent'),
 (4, 'Portal', '2026-12-17 11:00', 'Delivered');


INSERT INTO CommitteeDecision (case_id, decision_date, decision_outcome) VALUES
 (1, '2026-11-20 11:00', 'No Violation'),
 (2, '2026-11-25 11:00', 'Violation - Grade Penalty'),
 (4, '2026-12-15 14:00', 'Violation - Warning');


SELECT 'Instructor' AS table_name, COUNT(*) AS row_count FROM Instructor
UNION ALL SELECT 'Course', COUNT(*) FROM Course
UNION ALL SELECT 'Student', COUNT(*) FROM Student
UNION ALL SELECT 'Exam', COUNT(*) FROM Exam
UNION ALL SELECT 'ExamAllowedMaterial', COUNT(*) FROM ExamAllowedMaterial
UNION ALL SELECT 'Accommodation', COUNT(*) FROM Accommodation
UNION ALL SELECT 'Proctor', COUNT(*) FROM Proctor
UNION ALL SELECT 'ExamSession', COUNT(*) FROM ExamSession
UNION ALL SELECT 'ExamSessionAccommodation', COUNT(*) FROM ExamSessionAccommodation
UNION ALL SELECT 'ConsentRecord', COUNT(*) FROM ConsentRecord
UNION ALL SELECT 'TestingCenter', COUNT(*) FROM TestingCenter
UNION ALL SELECT 'TestingCenterBooking', COUNT(*) FROM TestingCenterBooking
UNION ALL SELECT 'SystemCheck', COUNT(*) FROM SystemCheck
UNION ALL SELECT 'IdentityVerification', COUNT(*) FROM IdentityVerification
UNION ALL SELECT 'Disconnection', COUNT(*) FROM Disconnection
UNION ALL SELECT 'Recording', COUNT(*) FROM Recording
UNION ALL SELECT 'AIEvent', COUNT(*) FROM AIEvent
UNION ALL SELECT 'ProctorAction', COUNT(*) FROM ProctorAction
UNION ALL SELECT 'Reviewer', COUNT(*) FROM Reviewer
UNION ALL SELECT 'Review', COUNT(*) FROM Review
UNION ALL SELECT 'AcademicIntegrityCommittee', COUNT(*) FROM AcademicIntegrityCommittee
UNION ALL SELECT 'IntegrityCase', COUNT(*) FROM IntegrityCase
UNION ALL SELECT 'StudentResponse', COUNT(*) FROM StudentResponse
UNION ALL SELECT 'Appeal', COUNT(*) FROM Appeal
UNION ALL SELECT 'CaseNotification', COUNT(*) FROM CaseNotification
UNION ALL SELECT 'CommitteeDecision', COUNT(*) FROM CommitteeDecision;


GO