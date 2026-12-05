USE CourseCompassDB;
GO

INSERT INTO dbo.RegistrationPolicy (MinCredits, MaxCredits)
VALUES (3, 18);

INSERT INTO dbo.CourseSections (
    SectionId, CourseCode, CourseName, Credits, DayOfWeek, StartTime, EndTime, Capacity, EnrolledCount
)
VALUES
    ('SEC-101', 'CSAI203', 'Software Engineering', 3, 'Sunday', '09:00', '10:30', 30, 5),
    ('SEC-102', 'MATH201', 'Probability & Statistics', 3, 'Sunday', '10:00', '11:30', 25, 4),
    ('SEC-103', 'PHYS202', 'Optics & Thermal Physics', 4, 'Tuesday', '12:00', '13:30', 20, 2);

INSERT INTO dbo.ScheduleDrafts (StudentId)
VALUES ('202507049'), ('202507533');

INSERT INTO dbo.ScheduleDraftItems (DraftId, SectionId)
SELECT DraftId, 'SEC-101' FROM dbo.ScheduleDrafts WHERE StudentId IN ('202507049', '202507533')
UNION ALL
SELECT DraftId, 'SEC-102' FROM dbo.ScheduleDrafts WHERE StudentId IN ('202507049', '202507533')
UNION ALL
SELECT DraftId, 'SEC-103' FROM dbo.ScheduleDrafts WHERE StudentId IN ('202507049', '202507533');
GO