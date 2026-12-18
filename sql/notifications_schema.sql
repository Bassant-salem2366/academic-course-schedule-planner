USE CourseCompassDB;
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