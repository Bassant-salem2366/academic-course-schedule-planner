USE [master];
GO

IF DB_ID('CourseCompassTestDB') IS NULL
BEGIN
    CREATE DATABASE [CourseCompassTestDB];
END
GO

ALTER DATABASE [CourseCompassTestDB] SET AUTO_CLOSE OFF;
GO

USE [CourseCompassTestDB];
GO

-- Set DB_NAME=CourseCompassTestDB in your environment to run tests isolated from CourseCompassDB.
IF OBJECT_ID('dbo.Users', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Users (
        userID INT PRIMARY KEY,
        fullName VARCHAR(100) NOT NULL,
        universityEmail VARCHAR(100) NOT NULL UNIQUE,
        passwordHash VARCHAR(255) NOT NULL,
        role VARCHAR(20) NOT NULL CHECK (role IN ('Administrator', 'Student')),
        accountStatus VARCHAR(20) NOT NULL DEFAULT 'Active'
            CHECK (accountStatus IN ('Locked', 'Deactivated', 'Active', 'Pending')),
        failedAttempts INT NOT NULL DEFAULT 0,
        lockedUntil DATETIME NULL
    );
END
GO

IF OBJECT_ID('dbo.Notifications', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.Notifications (
        notificationID INT IDENTITY(1,1) PRIMARY KEY,
        userID INT NOT NULL REFERENCES dbo.Users(userID),
        title VARCHAR(150) NOT NULL,
        message VARCHAR(1000) NOT NULL,
        notificationType VARCHAR(40) NOT NULL DEFAULT 'General',
        isRead BIT NOT NULL DEFAULT 0,
        emailSent BIT NOT NULL DEFAULT 0,
        createdAt DATETIME NOT NULL DEFAULT GETDATE()
    );
END
GO