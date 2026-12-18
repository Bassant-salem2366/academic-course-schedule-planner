USE CourseCompassDB;
GO

IF OBJECT_ID('dbo.FavoriteCourses', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.FavoriteCourses (
        favoriteID INT IDENTITY(1,1) PRIMARY KEY,
        studentNO INT NOT NULL REFERENCES dbo.Students(studentNO),
        courseCode VARCHAR(20) NOT NULL,
        savedAt DATETIME NOT NULL DEFAULT GETDATE(),
        CONSTRAINT UQ_Favorite_Student_Course UNIQUE (studentNO, courseCode)
    );
END
GO

IF OBJECT_ID('dbo.GpaScenarios', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.GpaScenarios (
        scenarioID INT IDENTITY(1,1) PRIMARY KEY,
        studentNO INT NOT NULL REFERENCES dbo.Students(studentNO),
        scenarioName VARCHAR(100) NOT NULL,
        projectedGPA DECIMAL(3,2) NOT NULL,
        addedCredits INT NOT NULL,
        itemsJson NVARCHAR(MAX) NOT NULL,
        createdAt DATETIME NOT NULL DEFAULT GETDATE(),
        CONSTRAINT UQ_Scenario_Student_Name UNIQUE (studentNO, scenarioName)
    );
END
GO