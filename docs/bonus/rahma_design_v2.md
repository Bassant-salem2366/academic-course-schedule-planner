# Design Document v2.0 — Registration, Draft, Enrollment & Waitlist Module

**Author:** Rahma Mohsen  
**Branch:** `feature/rahma-bonus`

## 1. Architecture Refactoring (Repository Pattern — 1C)
Data-access SQL queries have been decoupled into four explicit repository contracts in `src/repositories/registration_repositories.py`, matching the project's existing repository convention (`academic_repository.py`, `favorite_repository.py`):

- **`ScheduleDraftRepository` / `SqlScheduleDraftRepository`**: `get_draft_sections`, `add_section`, `remove_section`, `clear_draft`
- **`RegistrationPolicyRepository` / `SqlRegistrationPolicyRepository`**: `get_active_policy`
- **`EnrollmentRepository` / `SqlEnrollmentRepository`**: `get_enrollments`, `get_registration_history` (**FR-24**), `enroll_with_transaction`, `drop_with_transaction`
- **`WaitlistRepository` / `SqlWaitlistRepository`**: `list_requests`, `cancel_request` (**FR-25**)

## 2. Transactions & Rollback Integrity
- `SqlEnrollmentRepository.enroll_with_transaction()` checks duplicate enrollment, performs row-count-guarded seat updates (`WHERE SectionId = ? AND EnrolledCount < Capacity`), inserts `CONFIRMED` enrollments, clears the draft, and calls `conn.commit()`. Any exception triggers `conn.rollback()` and closes the connection in `finally`.
- `SqlEnrollmentRepository.drop_with_transaction()` deletes the confirmed enrollment and safely decrements `EnrolledCount` inside a single transaction with rollback on failure.
- `SqlWaitlistRepository.cancel_request()` updates only active `WAITING` requests to `CANCELLED` and rolls back if no active request matches.

## 3. New Bonus Functional Requirements
- **FR-24 — Registration History:** `SqlEnrollmentRepository.get_registration_history(student_id)` returns all enrollment records (newest first) joined with course codes and titles.
- **FR-25 — Cancel Waitlist Request:** `SqlWaitlistRepository.cancel_request(student_id, section_id)` cancels an active `WAITING` waitlist request safely inside a transaction.

## 4. Updated UML Diagram
See `docs/bonus/rahma_class_diagram.puml` (PlantUML class diagram showing Controllers, Repository interfaces/SQL implementations, and Models).

## 5. Testing Summary
- **Unit Tests (2 new):** `tests/unit/test_rahma_bonus_unit.py`
  - `test_fr24_registration_history_returns_ordered_entries`
  - `test_fr25_cancel_waitlist_request_and_missing_entry`
- **Integration Tests:** `tests/integration/test_rahma_bonus_integration.py`
  - `test_full_registration_rollback_and_drop_transaction_flow`
  - `test_enrollment_repository_rolls_back_on_full_second_section`
  - `test_waitlist_repository_cancel_integration`