

USE MERSAD_DB;
GO

SELECT
    tcb.booking_id      AS [Booking ID],
    s.student_id        AS [Student ID],
    s.name              AS [Student Name],
    c.course_id         AS [Course Code],
    c.title             AS [Course Title],
    e.exam_id           AS [Exam ID],
    e.exam_date         AS [Exam Date],
    tc.center_id        AS [Center ID],
    tc.name             AS [Testing Center],
    tc.location         AS [Location],
    tcb.seat_number     AS [Seat Number],
    tcb.booking_status  AS [Booking Status],
    tcb.booking_time    AS [Booking Time]
FROM Student s,
     TestingCenterBooking tcb,
     Exam e,
     Course c,
     TestingCenter tc
WHERE tcb.student_id = s.student_id
  AND tcb.exam_id    = e.exam_id
  AND e.course_id    = c.course_id
  AND tcb.center_id  = tc.center_id
ORDER BY e.exam_date, tc.name, tcb.seat_number;
GO
