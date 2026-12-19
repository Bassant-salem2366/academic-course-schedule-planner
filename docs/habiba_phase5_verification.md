# CourseCompass - Phase 5 Testing and Verification

Student: Habiba Emam Fathi
Student ID: 202510585
Branch: phase5/habiba
Date: 18 December 2026

## 1. Implementation Summary

- FR-07: Course eligibility and prerequisite validation.
- FR-11: Degree progress and missing requirements.
- FR-10: Waitlist interface and service integration points.
- FR-18: Semester settings interface and validation.
- FR-20: Section change detection and notification integration.
- FR-15: PDF and ICS export and print-friendly timetable.
- Student and administrator dashboards.
- Shared navigation and FAQ.
- Responsive design improvements.
- GitHub Actions and Docker verification.

## 2. Unit Testing Results

| Component | Tests | Passed | Failed |
|---|---:|---:|---:|
| Prerequisites | 8 | 8 | 0 |
| Course Controller | 4 | 4 | 0 |
| Degree Progress | 7 | 7 | 0 |
| Waitlist | 6 | 6 | 0 |
| Semester Settings | 9 | 9 | 0 |
| Section Changes | 10 | 10 | 0 |
| Schedule Export | 10 | 10 | 0 |
| Dashboard and FAQ | 8 | 8 | 0 |
| Total | 62 | 62 | 0 |

Testing tools:
- pytest
- unittest.mock
- Flask test client

Command:
python -m pytest tests/unit -v

All 62 tests passed on macOS and GitHub Actions on Linux.
Database-dependent operations were mocked where required.

## 3. CI/CD and Docker

GitHub Actions automated dependency installation and unit testing.
Docker image build and Flask application startup were verified.

Final verified results:
- Unit tests: 62 passed.
- Docker build: Passed.
- Container startup: Passed.
- FAQ endpoint: HTTP 200.

Evidence:
https://github.com/Bassant-salem2366/academic-course-schedule-planner/actions/runs/50235314407

## 4. Non-Functional Requirements

NFR-03 - Usability:
Responsive dashboards, shared navigation and mobile
table layouts were implemented.

Manual mobile registration testing and the three-click
acceptance criterion still require verification.

NFR-06 - Compatibility:
The application passed automated tests on macOS and Linux.

Manual compatibility testing on Chrome, Firefox, Edge
and Safari remains pending.

## 5. Team Integration Handoff

The following configuration providers must be connected
to the team data and registration functions:

- DEGREE_PROGRESS_PROVIDER
- WAITLIST_LIST_PROVIDER
- WAITLIST_JOIN_PROVIDER
- SEMESTER_SETTINGS_GET_PROVIDER
- SEMESTER_SETTINGS_SAVE_PROVIDER
- SECTION_CHANGE_PROVIDER
- SCHEDULE_EXPORT_PROVIDER

Actual corequisite schedule validation, notification delivery,
database persistence and complete registration workflows require
integrated testing with the other team members.

No SQL or database schema modifications were made
as part of Habiba's Phase 5 implementation.

## 6. Conclusion

The assigned application logic, interface components and automated
verification have been implemented and tested.

Final system acceptance requires team integration and
manual usability and browser compatibility testing.


## 7. Docker Re-verification - 19 December 2026

- Environment: macOS Apple Silicon, Docker 29.10.2.
- Docker image build: PASSED.
- SQL Server ODBC Driver 18 installation: PASSED.
- Container startup: PASSED.
- FAQ endpoint: HTTP 200.
- Login endpoint: HTTP 200.
- Live database connectivity: pending team verification.



## 8. Final Integrated Re-verification

- Date: 19 December 2026.
- Integrated baseline: main (654185f).
- Unit and integration tests: 235 passed, 0 failed.
- Docker image build: PASSED.
- Environment template loading: PASSED.
- Microsoft ODBC Driver 18: VERIFIED.
- FAQ, Login, Activate and Forgot Password: HTTP 200.
- Live database connectivity: pending team verification.
- SMTP delivery: not verified by this smoke test.


## 9. Browser Compatibility and Usability

Date: 19 December 2026.
Environment: macOS with Docker.

### NFR-06: Desktop Browser Smoke Testing

| Browser | Login | FAQ | Activation | Password Reset |
|---------|-------|-----|------------|----------------|
| Safari | PASS | PASS | PASS | PASS |
| Google Chrome | PASS | PASS | PASS | PASS |
| Firefox | PASS | PASS | PASS | PASS |
| Microsoft Edge | PASS | PASS | PASS | PASS |

All 16 public-page rendering checks passed in manual testing.

### NFR-03: Mobile Usability

- Browser: Firefox Responsive Design Mode.
- Viewport: 320 x 480.
- FAQ navigation, layout and text rendering: PASS.
- No visible overlapping elements in the tested view.

### Verification Limitations

- Authenticated workflows require live database integration.
- End-to-end registration and the three-click requirement
  remain pending verification.
- Full mobile compatibility of authenticated pages is pending.


## 10. Section Notifications and Pending Integration

### FR-20 Section Change Notifications

- Integrated SectionChangeNotifier with AdminCourseController.
- Supports instructor, room and schedule changes.
- Prevents duplicate notifications within each operation.
- All 19 section-change tests passed.
- New notification service coverage: 100%.
- Full test suite: 244 passed, 0 failed.
- Combined controller and repository coverage: 60%.

### Pending Database Provider Contracts

FR-11:
DEGREE_PROGRESS_PROVIDER(student_no) must return:
- Program courses.
- Current course codes.
- Prerequisite rules grouped by course code.

FR-18:
- SEMESTER_SETTINGS_GET_PROVIDER(semester_id).
- SEMESTER_SETTINGS_SAVE_PROVIDER(semester_id, settings).
- Database persistence of semester dates, registration
  windows and credit limits remains pending.

FR-20:
SECTION_CHANGE_RECIPIENTS_PROVIDER(section_no) must return
the enrolled students with userID and universityEmail.

The notification service uses the existing notify_and_email
function unless a notification provider is injected.

All verification was performed with mocked dependencies.
Live database integration and actual notification delivery
remain pending. No SQL modifications were made.

