"""Database-independent behavioral tests for registration SQL repositories."""
from unittest.mock import MagicMock, patch
import pytest

from src.repositories import registration_repositories as repo


@pytest.fixture
def database():
    connection = MagicMock()
    cursor = connection.cursor.return_value
    with patch.object(repo, 'get_connection', return_value=connection):
        yield connection, cursor


def test_get_draft_sections(database):
    connection, cursor = database
    cursor.fetchall.return_value = [('S1',)]
    assert repo.SqlScheduleDraftRepository().get_draft_sections(10) == [('S1',)]
    cursor.execute.assert_called_once()
    connection.close.assert_called_once()


@pytest.mark.parametrize('row,expected', [(None, 'not found'), ((20,20), 'full')])
def test_add_section_rejected(database, row, expected):
    connection, cursor = database
    cursor.fetchone.return_value = row
    result = repo.SqlScheduleDraftRepository().add_section(10, 'S1')
    assert result['success'] is False
    assert expected in result['message']
    connection.close.assert_called_once()


@pytest.mark.parametrize('existing', [True, False])
def test_add_section_success(database, existing):
    connection, cursor = database
    cursor.fetchone.side_effect = [(20, 1), (17,) if existing else None] + ([] if existing else [(17,)]) + [None]
    result = repo.SqlScheduleDraftRepository().add_section(10, 'S1')
    assert result['success'] is True
    connection.commit.assert_called_once()
    connection.close.assert_called_once()


def test_add_section_duplicate(database):
    connection, cursor = database
    cursor.fetchone.side_effect = [(20, 1), (17,), (1,)]
    result = repo.SqlScheduleDraftRepository().add_section(10, 'S1')
    assert result['success'] is False
    assert 'already' in result['message']
    connection.close.assert_called_once()


def test_add_section_error_rolls_back(database):
    connection, cursor = database
    cursor.execute.side_effect = RuntimeError('database error')
    result = repo.SqlScheduleDraftRepository().add_section(10, 'S1')
    assert result['success'] is False
    connection.rollback.assert_called_once()
    connection.close.assert_called_once()


@pytest.mark.parametrize('count,expected', [(1,True),(0,False)])
def test_remove_section(database, count, expected):
    connection, cursor = database
    cursor.rowcount = count
    assert repo.SqlScheduleDraftRepository().remove_section(10, 'S1') is expected
    connection.commit.assert_called_once()
    connection.close.assert_called_once()


def test_remove_section_raises_on_error(database):
    connection, cursor = database
    cursor.execute.side_effect = RuntimeError('broken')
    with pytest.raises(RuntimeError, match='broken'):
        repo.SqlScheduleDraftRepository().remove_section(10, 'S1', raise_on_error=True)
    connection.rollback.assert_called_once()
    connection.close.assert_called_once()


def test_clear_draft_owned_connection(database):
    connection, cursor = database
    repo.SqlScheduleDraftRepository().clear_draft(10)
    connection.commit.assert_called_once()
    connection.close.assert_called_once()


def test_clear_draft_external_cursor(database):
    connection, cursor = database
    repo.SqlScheduleDraftRepository().clear_draft(10, cursor=cursor)
    cursor.execute.assert_called_once()
    connection.commit.assert_not_called()
    connection.close.assert_not_called()


def test_policy_found(database):
    connection, cursor = database
    cursor.fetchone.return_value = (3,18)
    cursor.description = [('MinCredits',), ('MaxCredits',)]
    assert repo.SqlRegistrationPolicyRepository().get_active_policy() == {'mincredits':3,'maxcredits':18}
    connection.close.assert_called_once()


def test_policy_missing(database):
    connection, cursor = database
    cursor.fetchone.return_value = None
    assert repo.SqlRegistrationPolicyRepository().get_active_policy() is None
    connection.close.assert_called_once()


def test_get_enrollments(database):
    connection, cursor = database
    cursor.fetchall.return_value = [(10, 'S1', 3, 'CONFIRMED')]
    assert len(repo.SqlEnrollmentRepository().get_enrollments(10)) == 1
    connection.close.assert_called_once()


def test_get_registration_history(database):
    connection, cursor = database
    cursor.fetchall.return_value = [(5, 'S1', None, None, 3, 'CONFIRMED')]
    history = repo.SqlEnrollmentRepository().get_registration_history(10)
    assert history[0]['course_code'] == ''
    assert history[0]['course_name'] == ''
    connection.close.assert_called_once()


def test_enroll_on_cursor_success():
    cursor = MagicMock()
    cursor.fetchone.return_value = None
    cursor.rowcount = 1
    repo.SqlEnrollmentRepository().enroll_on_cursor(cursor, 10, [{'section_id':'S1','credits':3}], [])
    assert cursor.execute.call_count == 3


@pytest.mark.parametrize('already,full', [(True,False),(False,True)])
def test_enroll_on_cursor_rejects(already, full):
    cursor = MagicMock()
    cursor.fetchone.return_value = (1,) if already else None
    cursor.rowcount = 0 if full else 1
    full_sections = []
    with pytest.raises(ValueError):
        repo.SqlEnrollmentRepository().enroll_on_cursor(cursor, 10, [{'section_id':'S1','credits':3}], full_sections)
    assert full_sections == (['S1'] if full else [])


def test_enroll_transaction_success(database):
    connection, cursor = database
    cursor.fetchone.return_value = None
    cursor.rowcount = 1
    result = repo.SqlEnrollmentRepository().enroll_with_transaction(10, [{'section_id':'S1','credits':3}])
    assert result['success'] is True
    connection.commit.assert_called_once()
    connection.close.assert_called_once()


def test_enroll_transaction_rolls_back(database):
    connection, cursor = database
    cursor.fetchone.return_value = (1,)
    result = repo.SqlEnrollmentRepository().enroll_with_transaction(10, [{'section_id':'S1','credits':3}])
    assert result['success'] is False
    connection.rollback.assert_called_once()
    connection.close.assert_called_once()


@pytest.mark.parametrize('count,success', [(1,True),(0,False)])
def test_drop_transaction(database, count, success):
    connection, cursor = database
    cursor.rowcount = count
    result = repo.SqlEnrollmentRepository().drop_with_transaction(10, 'S1')
    assert result['success'] is success
    (connection.commit if success else connection.rollback).assert_called_once()
    connection.close.assert_called_once()


def test_drop_transaction_error(database):
    connection, cursor = database
    cursor.execute.side_effect = RuntimeError('broken')
    assert repo.SqlEnrollmentRepository().drop_with_transaction(10, 'S1')['success'] is False
    connection.rollback.assert_called_once()
    connection.close.assert_called_once()


def test_waitlist_list(database):
    connection, cursor = database
    cursor.fetchall.return_value = [(7,'S1','Waiting',2)]
    assert repo.SqlWaitlistRepository().list_requests(10) == [
        {'waitlist_id':7,'section_id':'S1','status':'Waiting','position':2}]
    connection.close.assert_called_once()


@pytest.mark.parametrize('count,success', [(1,True),(0,False)])
def test_waitlist_cancel(database, count, success):
    connection, cursor = database
    cursor.rowcount = count
    result = repo.SqlWaitlistRepository().cancel_request(10,'S1')
    assert result['success'] is success
    (connection.commit if success else connection.rollback).assert_called_once()
    connection.close.assert_called_once()


def test_waitlist_cancel_error(database):
    connection, cursor = database
    cursor.execute.side_effect = RuntimeError('broken')
    assert repo.SqlWaitlistRepository().cancel_request(10,'S1')['success'] is False
    connection.rollback.assert_called_once()
    connection.close.assert_called_once()
