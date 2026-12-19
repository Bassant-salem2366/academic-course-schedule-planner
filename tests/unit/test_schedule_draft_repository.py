from unittest.mock import Mock, patch

from src.repositories.registration_repositories import (
    SqlScheduleDraftRepository,
)


def test_add_section_success():
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.fetchone.side_effect = [
        (30, 10),  # Capacity, EnrolledCount
        (5,),      # Existing DraftId
        None,      # Section not already in draft
    ]

    with patch(
        "src.repositories.registration_repositories.get_connection",
        return_value=conn,
    ):
        result = SqlScheduleDraftRepository().add_section(1, 101)

    assert result["success"] is True
    conn.commit.assert_called_once()
    conn.rollback.assert_not_called()
    conn.close.assert_called_once()


def test_add_section_database_failure():
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.execute.side_effect = RuntimeError("Database error")

    with patch(
        "src.repositories.registration_repositories.get_connection",
        return_value=conn,
    ):
        result = SqlScheduleDraftRepository().add_section(1, 101)

    assert result["success"] is False
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
    conn.close.assert_called_once()


def test_add_section_full_capacity():
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.fetchone.return_value = (30, 30)

    with patch(
        "src.repositories.registration_repositories.get_connection",
        return_value=conn,
    ):
        result = SqlScheduleDraftRepository().add_section(1, 101)

    assert result["success"] is False
    assert result["full"] is True
    conn.commit.assert_not_called()
    conn.close.assert_called_once()


def test_add_duplicate_section():
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.fetchone.side_effect = [
        (30, 10),  # Available section
        (5,),      # Existing draft
        (1,),      # Section already in draft
    ]

    with patch(
        "src.repositories.registration_repositories.get_connection",
        return_value=conn,
    ):
        result = SqlScheduleDraftRepository().add_section(1, 101)

    assert result["success"] is False
    assert "already in your draft" in result["message"]
    conn.commit.assert_not_called()
    conn.close.assert_called_once()


def test_add_section_creates_new_draft():
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.fetchone.side_effect = [
        (30, 10),  # Available section
        None,      # No existing draft
        (5,),      # Newly created DraftId
        None,      # Section not already in draft
    ]

    with patch(
        "src.repositories.registration_repositories.get_connection",
        return_value=conn,
    ):
        result = SqlScheduleDraftRepository().add_section(1, 101)

    assert result["success"] is True
    conn.commit.assert_called_once()
    conn.rollback.assert_not_called()
    conn.close.assert_called_once()


def test_new_draft_rolls_back_when_section_insert_fails():
    conn = Mock()
    cursor = conn.cursor.return_value

    cursor.fetchone.side_effect = [
        (30, 10),  # Section has available capacity
        None,      # Student has no existing draft
        (5,),      # Newly created DraftId
        None,      # Section not already in draft
    ]

    def execute_query(query, *args):
        if "INSERT INTO dbo.ScheduleDraftItems" in query:
            raise RuntimeError("Insert failed")

    cursor.execute.side_effect = execute_query

    with patch(
        "src.repositories.registration_repositories.get_connection",
        return_value=conn,
    ):
        result = SqlScheduleDraftRepository().add_section(1, 101)

    assert result["success"] is False
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
    conn.close.assert_called_once()
