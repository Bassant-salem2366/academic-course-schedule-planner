# CourseCompass - Bonus Implementation

## Student Information

Name: Habiba Emam Fathi
ID: 202510585
Branch: bonus/habiba

## 1. Bonus Implementation Checklist

- 1A: Flask Blueprints.
- 1C: Academic Repository Pattern.
- 1D: Strategy Pattern for schedule export.
- FR-21: Favorite Courses.
- FR-22: Compare Course Sections.
- Bonus 3: Unit testing, integration testing,
  automated coverage and GitHub Actions.
- Updated UML diagrams and IEEE use cases.

## 2. Architecture and Design Patterns

### Flask Blueprints

Blueprints organize application routes into
separate controllers based on their responsibilities.

Benefits:
- Better code organization.
- Easier maintenance.
- Separation of application features.

Trade-off:
Each Blueprint must be registered in the application.

### Repository Pattern

AcademicRepository defines the data access interface.
AcademicDataRepository implements it using
the existing model functions.

Benefits:
- Separates controllers from data access.
- Supports mock repositories during testing.
- Makes data access easier to maintain.

Trade-off:
Adds an additional layer to the application.

### Strategy Pattern

The Strategy Pattern is applied to schedule export.

Classes:
- ExportStrategy
- PDFExportStrategy
- ICSExportStrategy
- ScheduleExporter

Benefits:
- Separates PDF and ICS export logic.
- Supports interchangeable export formats.
- Makes testing and future extension easier.

Trade-off:
Requires additional classes for different strategies.

## 3. New Functional Requirements

### FR-21: Favorite Courses

Students can view, add and remove favorite courses.
Validation prevents duplicate and invalid courses.

Database persistence requires team integration.

### FR-22: Compare Course Sections

Students can compare two different sections
of the same course according to:

- Instructor.
- Room.
- Schedule.
- Capacity.
- Available seats.

## 4. Testing Results

Unit Tests: 102
Integration Tests: 19
Total Passed Tests: 121
Failed Tests: 0

Overall controller and repository coverage: 61%.

Coverage of the selected controllers and
repositories worked on by Habiba: 83.1%.

The project-wide 80% coverage target still
requires additional team testing.

## 5. CI/CD Evidence

GitHub Actions successfully executed the
automated tests and Docker verification.

Workflow:

https://github.com/Bassant-salem2366/academic-course-schedule-planner/actions/runs/50242563500

## 6. Updated Documentation

- IEEE Use Case UC-21.
- IEEE Use Case UC-22.
- Use Case Diagram.
- Updated Class Diagram.
- Updated Course Search Sequence Diagram.
- Updated Login Sequence Diagram.
- Additional Export Strategy Sequence Diagram.

## 7. Team Integration

The implementation follows Python, Flask and MVC.

No SQL or database schema modifications were made.

Final repository integration, database persistence,
application factory verification and project-wide
coverage require the remaining team contributions.

## 8. Conclusion

The assigned bonus application logic,
design patterns and automated tests were implemented.

The final team submission requires merging,
integrated testing and assembling the versioned
SRS, Design Document and Bonus Report.