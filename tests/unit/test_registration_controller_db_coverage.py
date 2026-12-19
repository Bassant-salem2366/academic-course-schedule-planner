"""Isolated transaction tests for RegistrationController (no live SQL Server)."""
from unittest.mock import Mock, patch
import importlib
import pytest

registration_module = importlib.import_module('controllers.RegistrationController')
RegistrationController = registration_module.RegistrationController

ROW = ('SEC-1', 'CSAI203', 'Software Engineering', 3, 'Monday', '09:00', '10:00', 30, 4)


def setup_db(rows=None, policy=None):
    conn = Mock()
    cursor = conn.cursor.return_value
    cursor.fetchall.return_value = [ROW] if rows is None else rows
    cursor.fetchone.return_value = policy
    cursor.description = [('registrationstart',), ('registrationend',), ('mincredits',), ('maxcredits',)]
    return conn, cursor


def controller(conflicts=None, credit_valid=True, eligible=True):
    schedule = Mock()
    schedule.detect_time_conflicts.return_value = [] if conflicts is None else conflicts
    schedule.validate_credit_hours.return_value = {'valid': credit_valid, 'message': 'Credit hours rejected'}
    instance = RegistrationController(schedule_controller=schedule)
    instance.check_draft_eligibility = Mock(return_value={
        'eligible': eligible,
        'ineligible': [] if eligible else [{'section_id': 'SEC-1', 'reason': 'Missing prerequisite'}],
    })
    return instance


def run_registration(instance, conn, **kwargs):
    with patch.object(registration_module, 'get_connection', return_value=conn):
        return instance.register_schedule_db('STUDENT-1', **kwargs)


def test_database_unavailable():
    with patch.object(registration_module, 'get_connection', None):
        result = controller().register_schedule_db('STUDENT-1')
    assert result['success'] is False
    assert 'unavailable' in result['message'].lower()


def test_empty_draft_rolls_back_and_closes():
    conn, _ = setup_db(rows=[])
    result = run_registration(controller(), conn)
    assert result['success'] is False
    assert 'empty' in result['message'].lower()
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
    conn.close.assert_called_once()


@pytest.mark.parametrize('policy', [
    ('2999-01-01', None, None, None),
    (None, '2000-01-01', None, None),
])
def test_registration_window_closed(policy):
    from datetime import datetime
    values = tuple(datetime.fromisoformat(v) if isinstance(v, str) else v for v in policy)
    conn, _ = setup_db(policy=values)
    result = run_registration(controller(), conn)
    assert result['success'] is False
    assert 'window is closed' in result['message']
    assert result['rejected'][0]['section_id'] == 'SEC-1'
    conn.rollback.assert_called_once()
    conn.close.assert_called_once()


def test_time_conflicts_reject_transaction():
    conn, _ = setup_db()
    result = run_registration(controller(conflicts=[{'reason': 'overlap'}]), conn)
    assert result['success'] is False
    assert result['conflicts']
    assert 'time conflicts' in result['message']
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
    conn.close.assert_called_once()


def test_invalid_credit_hours_reject_transaction():
    conn, _ = setup_db()
    result = run_registration(controller(credit_valid=False), conn)
    assert result['success'] is False
    assert result['message'] == 'Credit hours rejected'
    conn.rollback.assert_called_once()
    conn.close.assert_called_once()


def test_missing_prerequisites_reject_transaction():
    conn, _ = setup_db()
    result = run_registration(controller(eligible=False), conn)
    assert result['success'] is False
    assert result['rejected'][0]['section_id'] == 'SEC-1'
    conn.rollback.assert_called_once()
    conn.close.assert_called_once()


def test_successful_transaction_enrolls_commits_and_notifies():
    conn, cursor = setup_db()
    instance = controller()
    with patch('src.repositories.registration_repositories.SqlEnrollmentRepository') as repo, \
         patch.object(registration_module, '_send_notification_safely') as notify:
        result = run_registration(instance, conn, user_id=7, recipient_email='student@example.com')
    assert result['success'] is True
    assert result['accepted'] == [{'section_id': 'SEC-1', 'reason': 'Enrolled successfully'}]
    assert len(result['enrollments']) == 1
    repo.return_value.enroll_on_cursor.assert_called_once()
    assert repo.return_value.enroll_on_cursor.call_args.args[0] is cursor
    conn.commit.assert_called_once()
    conn.rollback.assert_not_called()
    conn.close.assert_called_once()
    notify.assert_called_once()


def test_repository_failure_rolls_back_and_marks_full_section():
    conn, _ = setup_db()
    def fail(_cursor, _student, _sections, full_sections):
        full_sections.append('SEC-1')
        raise RuntimeError('section full')
    with patch('src.repositories.registration_repositories.SqlEnrollmentRepository') as repo:
        repo.return_value.enroll_on_cursor.side_effect = fail
        result = run_registration(controller(), conn)
    assert result['success'] is False
    assert result['full_sections'] == ['SEC-1']
    assert result['rejected'][0]['waitlist_available'] is True
    conn.rollback.assert_called_once()
    conn.commit.assert_not_called()
    conn.close.assert_called_once()


def test_connection_failure_does_not_attempt_close():
    with patch.object(registration_module, 'get_connection', side_effect=RuntimeError('connection failed')):
        result = controller().register_schedule_db('STUDENT-1')
    assert result['success'] is False
    assert 'connection failed' in result['message']


def test_query_failure_rolls_back_and_closes():
    conn, cursor = setup_db()
    cursor.execute.side_effect = RuntimeError('query failed')
    result = run_registration(controller(), conn)
    assert result['success'] is False
    assert 'query failed' in result['message']
    conn.rollback.assert_called_once()
    conn.close.assert_called_once()


def test_policy_credit_limits_are_used():
    conn, _ = setup_db(policy=(None, None, 3, 18))
    instance = controller(credit_valid=False)
    with patch.object(registration_module, 'RegistrationPolicy') as policy_type:
        result = run_registration(instance, conn)
    assert result['success'] is False
    policy_type.assert_called_once_with(min_credits=3, max_credits=18)
    assert instance.schedule_controller.validate_credit_hours.call_args.kwargs['policy'] is policy_type.return_value


def test_no_policy_row_uses_default_policy():
    conn, _ = setup_db(policy=None)
    default_policy = Mock()
    instance = controller(credit_valid=False)
    instance.policy = default_policy
    run_registration(instance, conn)
    assert instance.schedule_controller.validate_credit_hours.call_args.kwargs['policy'] is default_policy
