IF OBJECT_ID('dbo.ScheduleDraftItems', 'U') IS NOT NULL DROP TABLE dbo.ScheduleDraftItems;
IF OBJECT_ID('dbo.ScheduleDrafts', 'U') IS NOT NULL DROP TABLE dbo.ScheduleDrafts;
IF OBJECT_ID('dbo.Enrollments', 'U') IS NOT NULL DROP TABLE dbo.Enrollments;
IF OBJECT_ID('dbo.CourseSections', 'U') IS NOT NULL DROP TABLE dbo.CourseSections;
IF OBJECT_ID('dbo.RegistrationPolicy', 'U') IS NOT NULL DROP TABLE dbo.RegistrationPolicy;
GO

CREATE TABLE dbo.RegistrationPolicy (
    PolicyId INT IDENTITY(1,1) PRIMARY KEY,
    MinCredits INT NOT NULL DEFAULT 0,
    MaxCredits INT NOT NULL DEFAULT 18
);

CREATE TABLE dbo.CourseSections (
    SectionId VARCHAR(30) PRIMARY KEY,
    CourseCode VARCHAR(20) NOT NULL,
    CourseName VARCHAR(120) NOT NULL,
    Credits INT NOT NULL CHECK (Credits > 0),
    DayOfWeek VARCHAR(20) NOT NULL,
    StartTime VARCHAR(10) NOT NULL, -- 'HH:MM' e.g. '09:00'
    EndTime VARCHAR(10) NOT NULL,   -- 'HH:MM' e.g. '10:30'
    Capacity INT NOT NULL CHECK (Capacity > 0),
    EnrolledCount INT NOT NULL DEFAULT 0 CHECK (EnrolledCount >= 0)
);

CREATE TABLE dbo.ScheduleDrafts (
    DraftId INT IDENTITY(1,1) PRIMARY KEY,
    StudentId VARCHAR(30) NOT NULL UNIQUE
);

CREATE TABLE dbo.ScheduleDraftItems (
    DraftItemId INT IDENTITY(1,1) PRIMARY KEY,
    DraftId INT NOT NULL REFERENCES dbo.ScheduleDrafts(DraftId) ON DELETE CASCADE,
    SectionId VARCHAR(30) NOT NULL REFERENCES dbo.CourseSections(SectionId),
    CONSTRAINT UQ_Draft_Section UNIQUE (DraftId, SectionId)
);

CREATE TABLE dbo.Enrollments (
    EnrollmentId INT IDENTITY(1,1) PRIMARY KEY,
    StudentId VARCHAR(30) NOT NULL,
    SectionId VARCHAR(30) NOT NULL REFERENCES dbo.CourseSections(SectionId),
    Credits INT NOT NULL,
    Status VARCHAR(20) NOT NULL DEFAULT 'CONFIRMED',
    CONSTRAINT UQ_Student_Section UNIQUE (StudentId, SectionId)
);
GO