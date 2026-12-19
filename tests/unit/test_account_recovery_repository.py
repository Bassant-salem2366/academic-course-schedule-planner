from unittest.mock import Mock, patch

import pytest

from src.repositories.account_recovery_repository import (
    SqlAccountRecoveryRepository,
)


def test_find_account_by_email():
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.fetchone.return_value = (
        1,
        "Test Student",
        "student@example.com",
        "Active",
        "test-hash",
    )

    with patch(
        "src.repositories.account_recovery_repository.get_connection",
        return_value=conn,
    ):
        result = SqlAccountRecoveryRepository().find_by_email(
            "student@example.com"
        )

    assert result["userID"] == 1
    assert result["accountStatus"] == "Active"
    conn.close.assert_called_once()


def test_find_missing_account():
    conn = Mock()
    conn.cursor.return_value.fetchone.return_value = None

    with patch(
        "src.repositories.account_recovery_repository.get_connection",
        return_value=conn,
    ):
        assert SqlAccountRecoveryRepository().find_by_email(
            "missing@example.com"
        ) is None

    conn.close.assert_called_once()


def test_missing_password_hash():
    conn = Mock()
    conn.cursor.return_value.fetchone.return_value = None

    with patch(
        "src.repositories.account_recovery_repository.get_connection",
        return_value=conn,
    ):
        assert SqlAccountRecoveryRepository().get_password_hash(
            999
        ) is None

    conn.close.assert_called_once()


@pytest.mark.parametrize(
    "method,args",
    [
        ("activate", (1,)),
        ("reset_password", (1, "test-hash", "old-hash")),
    ],
)
def test_failed_write_rolls_back(method, args):
    conn = Mock()
    conn.cursor.return_value.execute.side_effect = RuntimeError(
        "Simulated database failure"
    )

    with patch(
        "src.repositories.account_recovery_repository.get_connection",
        return_value=conn,
    ):
        repo = SqlAccountRecoveryRepository()

        with pytest.raises(RuntimeError):
            getattr(repo, method)(*args)

    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
    conn.close.assert_called_once()


@pytest.mark.parametrize("updated_rows", [0, 1])
def test_password_reset_requires_matching_old_hash(updated_rows):
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.rowcount = updated_rows

    with patch(
        "src.repositories.account_recovery_repository.get_connection",
        return_value=conn,
    ):
        repo = SqlAccountRecoveryRepository()
        result = repo.reset_password(
            1,
            "new-password-hash",
            "expected-old-hash",
        )

    assert result == updated_rows

    sql, params = cursor.execute.call_args.args
    assert "passwordHash = ?" in sql
    assert "AND passwordHash = ?" in sql
    assert params == (
        "new-password-hash",
        1,
        "expected-old-hash",
    )

    conn.commit.assert_called_once()
    conn.close.assert_called_once()
