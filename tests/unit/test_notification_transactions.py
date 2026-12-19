from unittest.mock import Mock, patch

import pytest

from src import app as app_module
from models.notification_model import (
    create_notification,
    get_user_notifications,
    mark_notification_read,
)


@pytest.mark.parametrize(
    "operation,args",
    [
        (create_notification, (1001, "Title", "Message")),
        (mark_notification_read, (5, 1001)),
    ],
)
def test_notification_write_failure_rolls_back_and_closes(operation, args):
    conn = Mock()
    conn.cursor.return_value.execute.side_effect = RuntimeError("Database failure")

    with patch("models.notification_model.get_connection", return_value=conn):
        with pytest.raises(RuntimeError, match="Database failure"):
            operation(*args)

    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
    conn.close.assert_called_once()


def test_notification_read_failure_closes_connection():
    conn = Mock()
    conn.cursor.return_value.execute.side_effect = RuntimeError("Database failure")

    with patch("models.notification_model.get_connection", return_value=conn):
        with pytest.raises(RuntimeError, match="Database failure"):
            get_user_notifications(1001)

    conn.close.assert_called_once()


def test_mark_read_success_commits_and_checks_owner():
    conn = Mock()
    conn.cursor.return_value.rowcount = 1

    with patch("models.notification_model.get_connection", return_value=conn):
        updated = mark_notification_read(5, 1001)

    assert updated is True
    sql, params = conn.cursor.return_value.execute.call_args.args
    assert "notificationID = ? AND userID = ?" in sql
    assert params == (5, 1001)

    conn.commit.assert_called_once()
    conn.rollback.assert_not_called()
    conn.close.assert_called_once()
