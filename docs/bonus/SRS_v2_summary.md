# CourseCompass — SRS v2.0 Summary (Bonus Submission)

## Team Ownership
- **Bassant Salem (202507533):** FR-01, FR-02, FR-03, FR-05, FR-16, FR-17, FR-19, FR-20, FR-23, NFR-02, NFR-05
- **Habiba Emam Fathi (202510585):** FR-04, FR-06, FR-07, FR-10, FR-11, FR-15, FR-18, FR-20 (section changes), NFR-03, NFR-06
- **Rahma Mohsen (202507049):** FR-09, FR-12, FR-13

## Key Additions in SRS v2.0 (Phase 5 + Bonus)
- **FR-01 & FR-03 (Account Activation & Password Reset):** Signed, expiring tokens (`src/services/auth_tokens.py`) integrated with `email_service.py` (NFR-02 Security).
- **FR-17 (Target GPA Calculation):** Computes required average GPA over remaining credits with edge-case validation (`achievable`, `impossible`, `already_met`, `error`).
- **FR-20 (Notification Storage & Management):** Persistent `dbo.Notifications` table (`sql/notifications_schema.sql`) linked to email delivery with graceful fallback.
- **FR-23 (Save & Compare GPA Scenarios):** `GpaScenarioService` (`src/services/gpa_scenarios.py`) + `dbo.GpaScenarios` schema for saving, listing, and comparing projection scenarios.
- **1C Repository Pattern:** Abstract/concrete repositories in `src/repositories/bassant_repositories.py` (`SqlAccountRepository`, `SqlNotificationRepository`, `SqlFavoriteRepository`).
- **1D Adapter Pattern:** `EmailSender` interface with `SmtpEmailAdapter` and `InMemoryEmailAdapter` (`src/services/email_adapter.py`).
- **Database Unification & Test Isolation:** Unified `src/db.py` (`build_connection_string`) supporting `DB_NAME=CourseCompassTestDB` via `sql/test_database_setup.sql`.

## Automated Verification (Bassant's Suites)
| Test File | Type | Passed |
|---|---|---:|
| `tests/unit/test_target_gpa.py` | Unit | 4 |
| `tests/unit/test_auth_tokens.py` | Unit | 3 |
| `tests/unit/test_notifications.py` | Unit | 2 |
| `tests/unit/test_bassant_bonus.py` | Unit | 4 |
| `tests/integration/test_bassant_bonus_integration.py` | Integration | 3 |
| **Total** | | **16** |