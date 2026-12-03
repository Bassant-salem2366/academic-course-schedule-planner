-- ==========================================
-- CourseCompass Database
-- Course Catalog & Admin Course Management
-- ==========================================

-- 1. Create Database

IF DB_ID('CourseCompass') IS NULL
    CREATE DATABASE CourseCompass;
GO

USE CourseCompass;
GO


-- ==========================================
-- 2. Course Table
-- ==========================================

IF OBJECT_ID('dbo.Course', 'U') IS NULL
BEGIN

    CREATE TABLE dbo.Course
    (
        code VARCHAR(100) PRIMARY KEY,

        department VARCHAR(100) NOT NULL,

        title VARCHAR(100) NOT NULL,

        creditHours INT NOT NULL,

        description VARCHAR(500) NULL,

        CourseStatus VARCHAR(10) NOT NULL
            DEFAULT 'Active'
            CHECK (CourseStatus IN ('Active', 'Archived'))
    );

END;
GO


-- ==========================================
-- 3. Semester Table
-- ==========================================

IF OBJECT_ID('dbo.Semester', 'U') IS NULL
BEGIN

    CREATE TABLE dbo.Semester
    (
        semesterID INT PRIMARY KEY,

        name VARCHAR(50) UNIQUE NOT NULL,

        dropDeadline DATE NOT NULL,

        startDate DATE NOT NULL,

        endDate DATE NOT NULL,

        CHECK (endDate > startDate),

        CHECK (dropDeadline BETWEEN startDate AND endDate)
    );

END;
GO


-- ==========================================
-- 4. Section Table
-- ==========================================

IF OBJECT_ID('dbo.Section', 'U') IS NULL
BEGIN

    CREATE TABLE dbo.Section
    (
        sectionNo INT PRIMARY KEY,

        courseCode VARCHAR(100) NOT NULL,

        semesterID INT NOT NULL,

        capacity INT NOT NULL DEFAULT 0,

        enrolledCount INT NOT NULL DEFAULT 0,

        room VARCHAR(50) NULL,

        instructor VARCHAR(100) NOT NULL,

        SectionStatus VARCHAR(10) NOT NULL
            DEFAULT 'Active'
            CHECK (SectionStatus IN ('Active', 'Archived')),

        FOREIGN KEY (courseCode)
            REFERENCES dbo.Course(code),

        FOREIGN KEY (semesterID)
            REFERENCES dbo.Semester(semesterID),

        CHECK (capacity >= 0),

        CHECK (enrolledCount >= 0),

        CHECK (enrolledCount <= capacity)
    );

END;
GO


-- ==========================================
-- 5. TimeSlot Table
-- ==========================================

IF OBJECT_ID('dbo.TimeSlot', 'U') IS NULL
BEGIN

    CREATE TABLE dbo.TimeSlot
    (
        sectionNo INT NOT NULL,

        dayOfWeek VARCHAR(10) NOT NULL,

        startTime TIME NOT NULL,

        endTime TIME NOT NULL,

        PRIMARY KEY (sectionNo, dayOfWeek, startTime),

        FOREIGN KEY (sectionNo)
            REFERENCES dbo.Section(sectionNo),

        CHECK (dayOfWeek IN
        (
            'Sunday',
            'Monday',
            'Tuesday',
            'Wednesday',
            'Thursday',
            'Friday',
            'Saturday'
        )),

        CHECK (endTime > startTime)
    );

END;
GO


-- ==========================================
-- 6. PrerequisiteRule Table
-- ==========================================

IF OBJECT_ID('dbo.PrerequisiteRule', 'U') IS NULL
BEGIN

    CREATE TABLE dbo.PrerequisiteRule
    (
        ruleID INT IDENTITY(1,1) PRIMARY KEY,

        courseCode VARCHAR(100) NOT NULL,

        requiredCourseCode VARCHAR(100) NOT NULL,

        minimumGrade VARCHAR(5) NULL,

        ruleType VARCHAR(15) NOT NULL
            DEFAULT 'Prerequisite',

        groupNo INT NOT NULL DEFAULT 1,

        FOREIGN KEY (courseCode)
            REFERENCES dbo.Course(code),

        FOREIGN KEY (requiredCourseCode)
            REFERENCES dbo.Course(code),

        CHECK (courseCode <> requiredCourseCode),

        CHECK (ruleType IN
            ('Prerequisite', 'Corequisite')),

        CHECK (groupNo > 0),

        UNIQUE
        (
            courseCode,
            requiredCourseCode,
            ruleType,
            groupNo
        )
    );

END;
GO


-- ==========================================
-- 7. Verify Database Tables
-- ==========================================

SELECT DB_NAME() AS CurrentDatabase;

SELECT TABLE_NAME
FROM INFORMATION_SCHEMA.TABLES
WHERE TABLE_TYPE = 'BASE TABLE'
ORDER BY TABLE_NAME;
GO
-- ==========================================
