-- Query07: Instructor Exam Schedule
-- Purpose: Shows each instructor's exams along with the course each exam belongs to.
-- Tables: Instructor, Exam, Course (join of three relations).
-- How: Instructor joins Exam on instructor_id, then Exam joins Course on course_id.
-- Output: instructor, course code and title, exam date, duration, proctoring level,
--         and grade weight.
-- Order: by instructor name, then exam date, so each instructor's exams read as a timeline.
-- Use: gives each instructor a schedule of the exams they own.


USE MersadDB;
GO


SELECT i.instructor_id AS Instructor_ID,
       i.name AS Instructor_Name,
       c.course_id AS Course_Code,
       c.title AS Course_Title,
       e.exam_id AS Exam_ID,
       e.exam_date AS Exam_Date,
       e.duration_minutes AS Duration_Minutes,
       e.proctoring_level AS Proctoring_Level,
       e.grade_weight_percent AS Grade_Weight_Percent
FROM Instructor i
JOIN Exam e ON i.instructor_id = e.instructor_id
JOIN Course c ON e.course_id = c.course_id
ORDER BY i.name, e.exam_date;
GO