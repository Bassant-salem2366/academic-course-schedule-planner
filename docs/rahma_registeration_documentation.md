# Registration, Draft, and Timetable Module — Technical Documentation

**Owner:** Rahma Mohsen

## Overview
This module implements the student schedule draft, capacity enforcement, atomic course registration, course drop, notification integration, and timetable interface for the Academic Course Schedule Planner.

## Functional Requirements Covered
- **FR-07 — Add to Draft Backend**
  - `ScheduleController.add_course_to_draft(draft, section)` (in-memory) validates existence, seat availability, and duplicates.
  - `RegistrationController.add_to_draft_db(student_id, section_id)` creates `dbo.ScheduleDrafts` if missing and inserts into `dbo.ScheduleDraftItems`.
  - Route: `POST /draft/add/<section_id>` in `src/controllers/timetable_controller.py`.
- **FR-10 — Capacity Enforcement & Waitlist**
  - Prevents adding/registering full sections via `CourseSection.has_available_seat()` and row-count-checked SQL `UPDATE dbo.CourseSections SET EnrolledCount = EnrolledCount + 1 WHERE SectionId = ? AND EnrolledCount < Capacity`.
  - Returns `full_sections` and `waitlist_available` flags; UI displays a `Full` badge with a **Join Waitlist** link.
- **FR-13 — Course Registration & Transactions**
  - `RegistrationController.register_schedule()` and `register_schedule_db()` execute all-or-nothing registration with automatic rollback on any failure (time conflict, credit limit, unmet prerequisite/corequisite, duplicate enrollment, or full section).
- **FR-14 — Drop Course**
  - `RegistrationController.drop_course()` (in-memory) and `drop_course_db()` (transactional SQL) delete the `CONFIRMED` enrollment and decrement `EnrolledCount`.
  - Route: `POST /enrollment/drop/<section_id>` with CSRF protection and confirmation prompt.

## Algorithm & Service Integration
- **Time Conflict Detection (FR-09):** `ScheduleController.detect_time_conflicts()` runs in both `register_schedule()` and `register_schedule_db()`.
- **Credit Hour Validation (FR-12):** `ScheduleController.validate_credit_hours()` enforces `RegistrationPolicy` min/max limits.
- **Eligibility Check:** `RegistrationController.check_draft_eligibility()` invokes `src/services/prerequisites.check_eligibility()` before seat reservation.
- **Notifications:** `models.notification_model.notify_and_email()` is called safely after successful registration (`notification_type="Registration"`) and drop (`notification_type="Drop"`). Notification errors never roll back committed database changes.

## Non-Functional Requirements
- **NFR-03 — Usability:** Accessible `role="alert"` and `aria-live="polite"` feedback banners, disabled register button when draft is empty/conflicting/invalid, row-level conflict and full/waitlist badges, and drop confirmation dialog.
- **NFR-04 — Reliability & Integrity:** Atomic DB transactions (`commit()` / `rollback()`), guaranteed `conn.close()` in `finally`, CSRF validation on all `POST` routes, and non-blocking notifications.

## Modified & Added Files
- `src/controllers/ScheduleController.py`
- `src/controllers/RegistrationController.py`
- `src/controllers/timetable_controller.py`
- `src/templates/TimetableView.html`
- `src/static/TimetableView.css`
- `tests/unit/test_registr_workflow.py` (4 unit tests)
- `docs/rahma_registration_documentation.md`

## Running the Unit Tests
```bash
python3 tests/unit/test_register_workflow.py -v