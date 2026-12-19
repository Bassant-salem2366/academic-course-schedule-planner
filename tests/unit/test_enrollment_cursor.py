from unittest.mock import Mock

import pytest

from src.repositories.registration_repositories import SqlEnrollmentRepository


def section(section_id, credits=3):
    return {"section_id": section_id, "credits": credits}


def test_enrollment_uses_existing_cursor_without_commit():
    cursor = Mock()
    cursor.fetchone.return_value = None
    cursor.rowcount = 1
    full_sections = []

    SqlEnrollmentRepository().enroll_on_cursor(
        cursor, "S1", [section("SEC1")], full_sections
    )

    assert cursor.execute.call_count == 3
    assert full_sections == []
    cursor.connection.commit.assert_not_called()
    cursor.connection.rollback.assert_not_called()
    cursor.connection.close.assert_not_called()


def test_enrollment_rejects_duplicate():
    cursor = Mock()
    cursor.fetchone.return_value = (1,)

    with pytest.raises(ValueError, match="Already enrolled"):
        SqlEnrollmentRepository().enroll_on_cursor(
            cursor, "S1", [section("SEC1")], []
        )

    assert cursor.execute.call_count == 1


def test_enrollment_rejects_full_section():
    cursor = Mock()
    cursor.fetchone.return_value = None
    cursor.rowcount = 0
    full_sections = []

    with pytest.raises(ValueError, match="full"):
        SqlEnrollmentRepository().enroll_on_cursor(
            cursor, "S1", [section("SEC1")], full_sections
        )

    assert full_sections == ["SEC1"]
    assert cursor.execute.call_count == 2


def test_transaction_rolls_back_when_second_section_is_full(monkeypatch):
    from unittest.mock import MagicMock
    import src.repositories.registration_repositories as repository_module

    conn = MagicMock()
    cursor = conn.cursor.return_value
    cursor.fetchone.side_effect = [None, None]

    update_counts = iter([1, 0])

    def execute(sql, params=None):
        if "UPDATE dbo.CourseSections" in sql:
            cursor.rowcount = next(update_counts)

    cursor.execute.side_effect = execute

    monkeypatch.setattr(
        repository_module,
        "get_connection",
        lambda: conn,
    )

    result = SqlEnrollmentRepository().enroll_with_transaction(
        "S1",
        [section("SEC1"), section("SEC2")],
    )

    assert result["success"] is False
    assert result["full_sections"] == ["SEC2"]
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
    conn.close.assert_called_once()
