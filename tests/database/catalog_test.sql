USE CourseCompassDB;
GO

-- 9. Verify Sample Data
-- ==========================================

SELECT * FROM dbo.Course;

SELECT * FROM dbo.Semester;

SELECT * FROM dbo.Section;

SELECT * FROM dbo.TimeSlot;

SELECT * FROM dbo.PrerequisiteRule;
GO
-- 10. Test Course Catalog

SELECT
    C.code,
    C.title,
    C.department,
    C.creditHours,
    S.sectionNo,
    S.instructor,
    S.room,
    S.capacity,
    S.capacity - S.enrolledCount AS availableSeats,
    T.dayOfWeek,
    T.startTime,
    T.endTime,
    M.name AS Semester
FROM dbo.Course AS C

INNER JOIN dbo.Section AS S
    ON C.code = S.courseCode

INNER JOIN dbo.TimeSlot AS T
    ON S.sectionNo = T.sectionNo

INNER JOIN dbo.Semester AS M
    ON S.semesterID = M.semesterID;
GO
-- 11. Verify Database Constraints

DBCC CHECKCONSTRAINTS WITH ALL_CONSTRAINTS;
GO

-- 12. Verify Foreign Keys

SELECT
    name AS ForeignKeyName,
    OBJECT_NAME(parent_object_id) AS TableName,
    OBJECT_NAME(referenced_object_id) AS ReferencedTable
FROM sys.foreign_keys;
GO
