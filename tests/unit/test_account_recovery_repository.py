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
        ("reset_password", (1, "test-hash")),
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
