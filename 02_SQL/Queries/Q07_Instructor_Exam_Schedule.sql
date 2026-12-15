/* =====================================================================
   Q07 - Instructor Exam Schedule                       Owner: Member 1
   Technique : three-table INNER JOIN (Instructor, Exam, Course)
   Join path : Instructor.instructor_id = Exam.instructor_id   (Schedules)
               Course.course_id         = Exam.course_id       (Has_Exam)

   Explanation
   -----------
   Shows, for every instructor, the exams they scheduled: the course code
   and title, the exam start, the computed end time, duration, proctoring
   level and grade weight. Exam is the bridge table: it holds both foreign
   keys, so it is joined to Instructor and to Course.

   * exam end time is derived with DATEADD(MINUTE, duration_minutes,
     exam_date) instead of being stored (no redundant column).
   * [Schedule Status] labels each exam as Upcoming or Completed by
     comparing its date with the current date/time (SYSDATETIME()).
   * The proctoring level is shown with its meaning (BR-02), which also
     lets a reader confirm BR-01 (weight > 30% => level 2 or 3).
   * Sorted by instructor and then chronologically, so each instructor's
     timetable reads top to bottom.
   ===================================================================== */

USE MERSAD_DB;
GO

SELECT
    i.instructor_id                                     AS [Instructor ID],
    i.name                                              AS [Instructor],
    c.course_id                                         AS [Course Code],
    c.title                                             AS [Course Title],
    e.exam_id                                           AS [Exam ID],
    e.exam_date                                         AS [Exam Start],
    DATEADD(MINUTE, e.duration_minutes, e.exam_date)    AS [Exam End],
    e.duration_minutes                                  AS [Duration (min)],
    CASE e.proctoring_level
        WHEN 1 THEN 'L1 - Screen'
        WHEN 2 THEN 'L2 - Screen + Webcam'
        WHEN 3 THEN 'L3 - Screen + Webcam + Room/Audio'
    END                                                 AS [Proctoring Level],
    e.grade_weight_percent                              AS [Grade Weight %],
    CASE WHEN e.exam_date > SYSDATETIME() THEN 'Upcoming'
         ELSE 'Completed' END                           AS [Schedule Status]
FROM Instructor AS i
INNER JOIN Exam AS e
        ON e.instructor_id = i.instructor_id
INNER JOIN Course AS c
        ON c.course_id = e.course_id
ORDER BY i.name, e.exam_date;
GO
