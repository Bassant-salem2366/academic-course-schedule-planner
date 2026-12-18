import os
import sys
import unittest
from unittest.mock import MagicMock, patch
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))

from repositories.registration_repositories import (
    SqlEnrollmentRepository,
    SqlWaitlistRepository,
)
class TestRahmaBonusUnit(unittest.TestCase):
    """2 additional unit tests for FR-24 (Registration History) and FR-25 (Cancel Waitlist)."""

    def test_fr24_registration_history_returns_ordered_entries(self):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor
        mock_cursor.fetchall.return_value = [
            (2, "SEC-102", "CSAI204", "Algorithms", 3, "CONFIRMED"),
            (1, "SEC-101", "CSAI203", "Software Engineering", 3, "DROPPED"),
        ]
        repo = SqlEnrollmentRepository()
        with patch("repositories.registration_repositories.get_connection", return_value=mock_conn):
            history = repo.get_registration_history("202507533")

        self.assertEqual(len(history), 2)
        self.assertEqual(history[0]["section_id"], "SEC-102")
        self.assertEqual(history[0]["status"], "CONFIRMED")
        self.assertEqual(history[1]["section_id"], "SEC-101")
        self.assertEqual(history[1]["status"], "DROPPED")
        mock_conn.close.assert_called_once()

    def test_fr25_cancel_waitlist_request_and_missing_entry(self):
        mock_conn = MagicMock()
        mock_cursor = MagicMock()
        mock_conn.cursor.return_value = mock_cursor

        repo = SqlWaitlistRepository()
        with patch("repositories.registration_repositories.get_connection", return_value=mock_conn):
            mock_cursor.rowcount = 1
            res_ok = repo.cancel_request("202507533", "SEC-105")
            self.assertTrue(res_ok["success"])
            mock_conn.commit.assert_called_once()
            mock_cursor.rowcount = 0
            res_miss = repo.cancel_request("202507533", "SEC-999")
            self.assertFalse(res_miss["success"])
            self.assertIn("No active waitlist request", res_miss["message"])
            mock_conn.rollback.assert_called_once()

if __name__ == "__main__":
    unittest.main()