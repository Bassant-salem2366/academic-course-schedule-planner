from unittest.mock import Mock, patch

import pytest

from src import app as app_module
from models.waitlist_model import join_waitlist, list_waitlist


def test_join_waitlist_success_commits_and_closes():
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.fetchone.side_effect = [
        (30, 30),
        None,
        (1,),
    ]

    with patch(
        "models.waitlist_model.get_connection",
        return_value=conn,
    ):
        success, message = join_waitlist(1001, 201)

    assert success is True
    assert "position #1" in message
    conn.commit.assert_called_once()
    conn.rollback.assert_not_called()
    conn.close.assert_called_once()

    sql = cursor.execute.call_args_list[0].args[0]
    assert "UPDLOCK" in sql
    assert "HOLDLOCK" in sql


def test_join_waitlist_failure_rolls_back_and_closes():
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.execute.side_effect = RuntimeError("Database failure")

    with patch(
        "models.waitlist_model.get_connection",
        return_value=conn,
    ):
        with pytest.raises(RuntimeError, match="Database failure"):
            join_waitlist(1001, 201)

    conn.commit.assert_not_called()
    conn.rollback.assert_called_once()
    conn.close.assert_called_once()


def test_join_waitlist_duplicate_rolls_back():
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.fetchone.side_effect = [
        (30, 30),
        (1,),
    ]

    with patch(
        "models.waitlist_model.get_connection",
        return_value=conn,
    ):
        success, message = join_waitlist(1001, 201)

    assert success is False
    assert "already on the waitlist" in message
    conn.commit.assert_not_called()
    conn.rollback.assert_called_once()
    conn.close.assert_called_once()


def test_list_waitlist_failure_closes_connection():
    conn = Mock()
    conn.cursor.return_value.execute.side_effect = RuntimeError(
        "Database failure"
    )

    with patch(
        "models.waitlist_model.get_connection",
        return_value=conn,
    ):
        with pytest.raises(RuntimeError, match="Database failure"):
            list_waitlist(1001)

    conn.close.assert_called_once()
