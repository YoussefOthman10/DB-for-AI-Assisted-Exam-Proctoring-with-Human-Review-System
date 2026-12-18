/* ============================================================================
   MERSAD: AI-Assisted Exam Proctoring with Human Review
   File:  04_Bonus_Report/report_query.sql
   Owner: Member 2 - Monitoring & Technical (Bonus Report Owner)

   Purpose:
     Testing Center Booking Summary Report.
     - Groups total bookings by TestingCenter.
     - Breaks down counts by booking_status (Pending, Confirmed, Cancelled,
       Attended).
     - Supports optional @StartDate and @EndDate filtering on booking_time.
     - Explicitly DOES NOT compute occupancy percentage or remaining seat
       capacity because TestingCenter capacity is not in the approved schema.
   ============================================================================ */

USE MERSAD_DB;
GO

DECLARE @StartDate DATETIME2(0) = NULL; -- Example: '2026-11-01 00:00:00'
DECLARE @EndDate   DATETIME2(0) = NULL; -- Example: '2026-11-30 23:59:59'

SELECT
    tc.center_id AS CenterID,
    tc.name AS CenterName,
    tc.location AS CenterLocation,
    COUNT(b.booking_id) AS TotalBookings,
    SUM(CASE WHEN b.booking_status = 'Pending'   THEN 1 ELSE 0 END) AS PendingCount,
    SUM(CASE WHEN b.booking_status = 'Confirmed' THEN 1 ELSE 0 END) AS ConfirmedCount,
    SUM(CASE WHEN b.booking_status = 'Cancelled' THEN 1 ELSE 0 END) AS CancelledCount,
    SUM(CASE WHEN b.booking_status = 'Attended'  THEN 1 ELSE 0 END) AS AttendedCount
FROM dbo.TestingCenter AS tc
LEFT JOIN dbo.TestingCenterBooking AS b
    ON tc.center_id = b.center_id
   AND (@StartDate IS NULL OR b.booking_time >= @StartDate)
   AND (@EndDate   IS NULL OR b.booking_time <= @EndDate)
GROUP BY
    tc.center_id,
    tc.name,
    tc.location
ORDER BY
    TotalBookings DESC,
    tc.name ASC;
GO
