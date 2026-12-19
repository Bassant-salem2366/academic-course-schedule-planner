# Bassant Salem (202507533) — Verification Notes

## NFR-02: Security
- **Signed, expiring tokens (`FR-01` / `FR-03`)**: `src/services/auth_tokens.py` uses `itsdangerous` with a 1-hour expiry for account activation and password reset tokens (verified by `tests/unit/test_auth_tokens.py`).
- **Parameterized SQL queries**: All queries in `src/repositories/bassant_repositories.py` and `src/services/gpa_scenarios.py` use `?` parameter binding via `pyodbc` to prevent SQL injection.
- **Role-based access control**: Routes such as `/student/gpa` check `session.get("role") == "Student"` before serving data.
- **Note on HTTPS & OWASP ZAP**: Local development runs on HTTP (`http://127.0.0.1:5000`). For production deployment, place the app behind a TLS/HTTPS reverse proxy and run an automated OWASP ZAP baseline scan against the deployed URL before public release.

## NFR-05: Correctness (GPA & Target GPA)
- **4.0 scale formula**:
  - `projected_gpa = round((current_gpa * completed_credits + sum(grade_point_i * credits_i)) / (completed_credits + sum(credits_i)), 2)`
- **Target GPA formula (`FR-17`)**:
  - `required_gpa = (target_gpa * (completed_credits + remaining_credits) - current_gpa * completed_credits) / remaining_credits`
- **Edge cases verified**:
  - Returns `already_met` when the target is already achieved or exceeded.
  - Flags targets requiring `> 4.0` as unachievable.
  - Rejects negative credits or non-numeric input with explicit error messages.
- **Automated coverage**:
  - `tests/unit/test_target_gpa.py` (4 tests passed)
  - `tests/unit/test_bassant_bonus.py` (4 tests passed)
  - `tests/integration/test_bassant_bonus_integration.py` (3 tests passed)

## Database Configuration (Windows LocalDB & Docker)
- **Single source of truth**: `src/db.py` unifies connection handling (re-exported by `src/models/database.py` and `src/models/db_helper.py`).
- **Environment variables supported**:
  - `COURSECOMPASS_DB_CONNECTION` (full ODBC connection string override), or
  - `DB_SERVER`, `DB_NAME`, and `DB_DRIVER`.
- **Testing isolation**: In `src/app.py`, live SQL Server providers (`FAVORITES_REPOSITORY`, `WAITLIST_LIST_PROVIDER`, `WAITLIST_JOIN_PROVIDER`) are skipped when `config_name == "testing"` so CI unit tests run cleanly without a live SQL Server instance.
- **Windows LocalDB tip**: If `ODBC Driver 17` fails to resolve `(localdb)\MSSQLLocalDB`, run `sqllocaldb info MSSQLLocalDB`, copy the `Instance pipe name`, and set `$env:DB_SERVER` to that pipe name before starting `src/app.py`.
- **Docker**: Pass `COURSECOMPASS_DB_CONNECTION` or `DB_SERVER`/`DB_NAME`/`DB_DRIVER` as container environment variables pointing to the SQL Server container/host.