# CourseCompass — Bonus Development Progress

## Student Information

- Name: Habiba Emam Fathi
- ID: 202510585
- Branch: bonus/habiba

## 1. Implementation Checklist

- 1A: Flask Blueprints.
- 1B: Application Factory Pattern.
- 1C: Academic Repository Pattern and repository interfaces.
- 1D: Strategy Pattern for schedule export.
- FR-21: Favorite Courses.
- FR-22: Compare Course Sections.
- Automated unit and integration testing.
- CI/CD coverage pipeline.
- Updated UML diagrams and IEEE use cases.

## 2. Architecture and Design Patterns

### Flask Blueprints

The application uses 14 Flask Blueprints to organize routes according to their responsibilities.

Benefits:

- Improved organization.
- Separation of responsibilities.
- Easier maintenance.

Trade-off:

- Each Blueprint must be registered with the Flask application.

### Application Factory Pattern

The create_app(config_name) function creates and configures independent Flask application instances.

| Configuration | Debug    | Testing  |
| ------------- | -------- | -------- |
| Development   | Enabled  | Disabled |
| Testing       | Disabled | Enabled  |
| Production    | Disabled | Disabled |

The factory manages security settings, session lifetime, template directories and Blueprint registration.

Benefits:

- Independent application instances.
- Improved configuration management.
- Easier automated testing.

Trade-off:

- Additional initialization and configuration management.

Eight automated tests verify the factory implementation.

### Repository Pattern

AcademicRepository defines the data access interface, while AcademicDataRepository implements it using existing model functions.

Benefits:

- Separation of controllers from data access.
- Support for mock repositories.
- Improved testability.

Trade-off:

- An additional abstraction layer.

### Strategy Pattern

The Strategy Pattern supports interchangeable schedule export implementations through:

- ExportStrategy.
- PDFExportStrategy.
- ICSExportStrategy.
- ScheduleExporter.

Benefits:

- Separation of export algorithms.
- Easier extension and testing.

Trade-off:

- Additional strategy classes are required.

## 3. New Functional Requirements

### FR-21: Favorite Courses

The interface supports viewing, adding and removing favorite courses through the repository interface.

### FR-22: Compare Course Sections

Students can compare course sections according to instructor, room, schedule, capacity and available seats.

## 4. Testing Results

| Metric                   | Result |
| ------------------------ | -----: |
| Unit Tests Passed        |    157 |
| Integration Tests Passed |     19 |
| Total Tests Passed       |    176 |
| Failed Tests             |      0 |
| Project-wide Coverage    |    70% |

Selected controller coverage:

| Controller          | Coverage |
| ------------------- | -------: |
| Course Controller   |     100% |
| Waitlist Controller |     100% |
| Semester Controller |     100% |

## 5. CI/CD Verification

GitHub Actions successfully executed automated tests, measured coverage, built the Docker image and verified application startup.

Workflow:

[https://github.com/Bassant-salem2366/academic-course-schedule-planner/actions/runs/50275839039](https://github.com/Bassant-salem2366/academic-course-schedule-planner/actions/runs/50275839039)

## 6. Updated UML Documentation

- IEEE Use Cases UC-21 and UC-22.
- Use Case Diagram.
- Updated Class Diagram.
- Course Search Sequence Diagram.
- Login Sequence Diagram.
- Export Strategy Sequence Diagram.
- Application Factory Initialization Sequence Diagram.



## Re-verification - 19 December 2026

### Architecture Improvements

- Application Factory supports optional dependency injection.
- Admin Course Repository pattern implemented and tested.
- Semester Controller supports repository injection.
- Class and sequence diagrams updated.

### Testing Results

- Passed: 234 tests.
- Failed: 1 test.
- Combined controller and repository statement coverage: 63%.
- Application Factory: 12 tests passed.
- Admin Course Repository: 11 tests passed, 100% coverage.
- Export Controller: 100% coverage.
- Favorites Controller: 100% coverage.
- Progress Controller: 100% coverage.
- Admin Course Controller: 88% coverage.
- Semester Controller: 98% coverage.

### Outstanding Issues

- Existing waitlist provider isolation failure.
- Team-wide coverage target of 80% not yet achieved.
- Integrated CI verification pending.

These results supersede earlier testing results in this report.
No SQL or database schema modifications were made.


## Re-verification - 19 December 2026

### Architecture Improvements

- Application Factory supports optional dependency injection.
- Admin Course Repository pattern implemented and tested.
- Semester Controller supports repository injection.
- Class and sequence diagrams updated.

### Testing Results

- Passed: 234 tests.
- Failed: 1 test.
- Combined controller and repository statement coverage: 63%.
- Application Factory: 12 tests passed.
- Admin Course Repository: 11 tests passed, 100% coverage.
- Export Controller: 100% coverage.
- Favorites Controller: 100% coverage.
- Progress Controller: 100% coverage.
- Admin Course Controller: 88% coverage.
- Semester Controller: 98% coverage.

### Outstanding Issues

- Existing waitlist provider isolation failure.
- Team-wide coverage target of 80% not yet achieved.
- Integrated CI verification pending.

These results supersede earlier testing results in this report.
No SQL or database schema modifications were made.

