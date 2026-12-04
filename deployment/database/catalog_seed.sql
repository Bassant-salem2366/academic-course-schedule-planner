-- 8. Insert Sample Data
-- ==========================================

USE CourseCompassDB;
GO

-- Insert Courses

INSERT INTO dbo.Course
(code, department, title, creditHours, description)
VALUES
('CSAI101', 'CSAI', 'Introduction to Programming', 3,
 'Basic programming concepts'),

('CSAI201', 'CSAI', 'Data Structures', 3,
 'Stacks, queues, trees and graphs'),

('CSAI203', 'CSAI', 'Introduction to Software Engineering', 3,
 'Software development and design'),

('CSAI205', 'CSAI', 'Database Systems', 3,
 'Relational databases and SQL'),

('MATH105', 'Mathematics', 'Probability and Statistics', 3,
 'Probability and statistical distributions');
GO


-- Insert Semester

INSERT INTO dbo.Semester
(semesterID, name, dropDeadline, startDate, endDate)
VALUES
(1, 'Spring 2027', '2027-03-01',
 '2027-02-07', '2027-06-15');
GO


-- Insert Sections

INSERT INTO dbo.Section
(sectionNo, courseCode, semesterID,
 capacity, enrolledCount, room, instructor)
VALUES
(101, 'CSAI101', 1, 40, 0, 'A101', 'Instructor A'),
(102, 'CSAI101', 1, 30, 0, 'A102', 'Instructor B'),
(201, 'CSAI201', 1, 40, 0, 'B101', 'Instructor C'),
(203, 'CSAI203', 1, 50, 0, 'B102', 'Instructor D'),
(205, 'CSAI205', 1, 40, 0, 'C101', 'Instructor E'),
(105, 'MATH105', 1, 60, 0, 'C102', 'Instructor F');
GO


-- Insert Time Slots

INSERT INTO dbo.TimeSlot
(sectionNo, dayOfWeek, startTime, endTime)
VALUES
(101, 'Sunday', '09:00', '11:00'),
(102, 'Monday', '11:00', '13:00'),
(201, 'Tuesday', '09:00', '11:00'),
(203, 'Wednesday', '11:00', '13:00'),
(205, 'Thursday', '09:00', '11:00'),
(105, 'Sunday', '11:00', '13:00');
GO


-- Insert Prerequisite Rules

INSERT INTO dbo.PrerequisiteRule
(courseCode, requiredCourseCode,
 minimumGrade, ruleType, groupNo)
VALUES
('CSAI201', 'CSAI101', 'D', 'Prerequisite', 1),
('CSAI205', 'CSAI101', 'D', 'Prerequisite', 1);
GO


-- ==========================================
