USE CourseCompassDB;
GO

IF OBJECT_ID('dbo.WaitlistEntries', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.WaitlistEntries (
        waitlistID INT IDENTITY(1,1) PRIMARY KEY,
        studentNO INT NOT NULL REFERENCES dbo.Students(studentNO),
        sectionNo INT NOT NULL,
        position INT NOT NULL,
        status VARCHAR(30) NOT NULL DEFAULT 'Waiting',
        createdAt DATETIME NOT NULL DEFAULT GETDATE(),
        CONSTRAINT UQ_Waitlist_Student_Section UNIQUE (studentNO, sectionNo)
    );
END
GO