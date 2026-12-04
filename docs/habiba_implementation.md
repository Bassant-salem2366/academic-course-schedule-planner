# CourseCompass - Individual Implementation

## 1. Student Information

- Name: Habiba Emam Fathi
- Student ID: 202510585
- Project: CourseCompass
- Phase: Phase 4 - Implementation and Testing
- Branch: feature/habiba

## 2. Assigned Functional Requirements

- FR-04: Course Catalog Browsing
- FR-06: Course Search and Filtering
- FR-07: Course Details View
- FR-18: Admin Course and Section Management

## 3. Technologies Used

- Python
- Flask
- HTML
- CSS
- Jinja2
- Microsoft SQL Server
- SQL Server Management Studio (SSMS)
- pyodbc
- Git and GitHub
- Visual Studio Code
- unittest

## 4. System Architecture

The implementation follows the MVC architecture.

### Models

- database.py
- course.py
- admin_course.py

Models communicate with SQL Server and handle
database operations and data validation.

### Controllers

- course_controller.py
- admin_course_controller.py

Controllers receive HTTP requests, validate input,
call models and return the appropriate views.

### Views

- course_catalog.html
- course_details.html
- admin_base.html
- admin_courses.html
- admin_course_form.html
- admin_section_form.html
- admin_archive.html

### Stylesheets

- catalog.css
- admin_courses.css

## 5. Database Implementation

Database name: CourseCompass

Database tables:

1. Course
2. Section
3. Semester
4. TimeSlot
5. PrerequisiteRule

The database uses primary keys, foreign keys,
constraints and relational integrity.

Database files:

- deployment/database/catalog_schema.sql
- deployment/database/catalog_seed.sql
- tests/database/catalog_test.sql

Parameterized SQL queries are used for database
operations involving user input.

## 6. Implemented Functionalities

### FR-04: Course Catalog Browsing

- Display offered courses.
- Display course codes and titles.
- Display departments and credit hours.
- Display available sections.
- Display remaining seats.
- Exclude archived courses and sections.

### FR-06: Course Search and Filtering

- Search by course code.
- Search by course title.
- Search by department.
- Partial matching.
- Case-insensitive searching.
- Reset search.
- Display a message when no results are found.

### FR-07: Course Details View

- Display course information.
- Display course description.
- Display credit hours.
- Display prerequisite and corequisite rules.
- Display available sections.
- Display instructors and rooms.
- Display section days and times.
- Display capacity and remaining seats.
- Display archived course information.

Student-specific eligibility and adding sections
to a draft require team integration.

### FR-18: Admin Course and Section Management

- Display the administration dashboard.
- Add courses.
- Edit courses.
- Archive courses.
- Add sections.
- Edit sections.
- Archive sections.
- Manage multiple time slots.
- Prevent duplicate course codes.
- Prevent duplicate section numbers.
- Detect room conflicts.
- Detect instructor conflicts.
- Detect overlapping time slots.
- Validate section capacity.
- Prevent capacity below current enrollment.
- Preserve records during archiving.
- Use transactions for database write operations.

## 7. Application Routes

| Method | Route |
|--------|-------|
| GET | / |
| GET | /courses |
| GET | /courses/<code> |
| GET | /admin/courses |
| GET, POST | /admin/courses/add |
| GET, POST | /admin/courses/<code>/edit |
| GET, POST | /admin/courses/<code>/archive |
| GET, POST | /admin/sections/add |
| GET, POST | /admin/sections/<section_no>/edit |
| GET, POST | /admin/sections/<section_no>/archive |

## 8. Installation and Execution

### Database Setup

Use SQL Server and SSMS.

For a fresh local test database:

1. Create the CourseCompass database.
2. Execute catalog_schema.sql.
3. Execute catalog_seed.sql.
4. Execute catalog_test.sql.

Do not rerun the schema or seed scripts
on an already initialized database without
checking the existing tables and records.

### Python Setup on Windows

From the project root:

    python -m venv .venv
    .venv\Scripts\activate.bat
    python -m pip install -r requirements.txt

### Start SQL Server LocalDB

    sqllocaldb start MSSQLLocalDB

### Run the Application

    python -m flask --app src.app run --port 5006

### Student Catalog

    http://127.0.0.1:5006/courses

### Local Admin Testing

For standalone local testing only:

    set COURSECOMPASS_ADMIN_TEST=1
    python -m flask --app src.app run --port 5006

Admin page:

    http://127.0.0.1:5006/admin/courses

The temporary admin test mode must not be used
as production authentication.

## 9. Automated Testing

Testing framework: Python unittest

Test files:

- test_catalog.py
- test_course_details.py
- test_admin_courses.py
- test_admin_sections.py

Run tests from the project root on Windows:

    python -m unittest discover -s tests/functional -p "test_*.py" -v

Tests require the local SQL Server test database
and the expected sample data.

## 10. Test Results

| Test Category | Total | Passed |
|---------------|-------|--------|
| Catalog and Search | 9 | 9 |
| Course Details | 9 | 9 |
| Admin Courses | 9 | 9 |
| Admin Sections | 12 | 12 |
| Total | 39 | 39 |

- Passed: 39
- Failed: 0
- Errors: 0
- Success rate: 100%
- Recorded execution time: 0.338 seconds

Test evidence:

tests/functional/TEST_RESULTS.txt

## 11. Integration Dependencies

The following items require integration with
other team members:

- Administrator authentication and authorization.
- Student-specific prerequisite eligibility.
- Adding course sections to a schedule draft.
- Shared database integration.
- Final system integration testing.

## 12. Known Limitations

- LocalDB execution requires Windows.
- The admin authorization mechanism is temporary.
- Automated tests depend on sample database records.
- Catalog and details semester-selection behavior
  requires alignment during integration.
- Full system testing has not yet been performed.

## 13. Implementation Status

The standalone implementation has been developed,
tested and uploaded to feature/habiba.

All 39 recorded functional tests passed.

The implemented modules are prepared for
subsequent team integration.