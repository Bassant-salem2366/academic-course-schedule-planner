"""Focused behavioral tests for in-memory and SQL-backed GPA scenarios.

No live database is used: SQL connections and cursors are mocked.
"""
import os
import sys
from unittest.mock import MagicMock

import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'src')))
from services.gpa_scenarios import GpaScenarioService, SqlGpaScenarioRepository, _compute_projection
from models.gpa_model import GRADE_POINTS


def test_projection_rejects_negative_completed_credits():
    with pytest.raises(ValueError, match='negative'):
        _compute_projection(2.5, -1, [])


def test_projection_empty_credits():
    assert _compute_projection(0, 0, []) == (0.0, 0, 0, [])


def test_projection_skips_invalid_grades_and_nonpositive_credits():
    grade = next(iter(GRADE_POINTS))
    result = _compute_projection(2, 10, [(0, grade), (-3, grade), (3, 'INVALID'), (2, grade)])
    assert result[1:] == (2, 12, [[2, grade]])
    assert result[0] == round((20 + GRADE_POINTS[grade] * 2) / 12, 2)


def test_projection_preserves_prior_gpa_when_no_valid_courses():
    assert _compute_projection(2.5, 20, [(3, 'INVALID')]) == (2.5, 0, 20, [])


def test_in_memory_scenario_requires_name():
    service = GpaScenarioService()
    with pytest.raises(ValueError, match='name'):
        service.save_scenario('s1', '  ', 2.0, 20, [])


def test_in_memory_save_and_list_student_isolation():
    service = GpaScenarioService()
    saved = service.save_scenario('s1', '  Plan A  ', 2.0, 20, [])
    assert saved['name'] == 'Plan A'
    assert service.list_scenarios('s1') == [saved]
    assert service.list_scenarios('s2') == []


def test_in_memory_overwrites_same_named_scenario():
    service = GpaScenarioService()
    service.save_scenario('s1', 'A', 2.0, 20, [])
    service.save_scenario('s1', 'A', 3.0, 20, [])
    assert len(service.list_scenarios('s1')) == 1
    assert service.list_scenarios('s1')[0]['projected_gpa'] == 3.0


def test_in_memory_compare_missing_scenario():
    with pytest.raises(KeyError, match='Both scenarios'):
        GpaScenarioService().compare_scenarios('s1', 'A', 'B')


@pytest.mark.parametrize('a,b,expected', [(3.0, 2.0, 'A'), (2.0, 3.0, 'B'), (2.0, 2.0, 'Tie')])
def test_in_memory_compare_outcomes(a, b, expected):
    service = GpaScenarioService()
    service.save_scenario('s1', 'A', a, 20, [])
    service.save_scenario('s1', 'B', b, 20, [])
    result = service.compare_scenarios('s1', 'A', 'B')
    assert result['higher_scenario'] == expected
    assert result['gpa_difference'] == round(a - b, 2)


def fake_sql_repository(rows=None):
    connection = MagicMock()
    cursor = connection.cursor.return_value
    cursor.fetchall.return_value = [] if rows is None else rows
    repository = SqlGpaScenarioRepository(connection_factory=lambda: connection)
    return repository, connection, cursor


def test_sql_save_requires_name_without_connecting():
    factory = MagicMock()
    repository = SqlGpaScenarioRepository(connection_factory=factory)
    with pytest.raises(ValueError, match='name'):
        repository.save_scenario('s1', '', 2.0, 20, [])
    factory.assert_not_called()


def test_sql_save_commits_and_closes():
    repository, conn, cursor = fake_sql_repository()
    result = repository.save_scenario('s1', '  Plan A  ', 2.0, 20, [])
    assert result['name'] == 'Plan A'
    assert result['projected_gpa'] == 2.0
    cursor.execute.assert_called_once()
    assert 'dbo.GpaScenarios' in cursor.execute.call_args.args[0]
    conn.commit.assert_called_once()
    conn.close.assert_called_once()


def test_sql_save_closes_when_query_fails():
    repository, conn, cursor = fake_sql_repository()
    cursor.execute.side_effect = RuntimeError('db error')
    with pytest.raises(RuntimeError, match='db error'):
        repository.save_scenario('s1', 'Plan', 2.0, 20, [])
    conn.commit.assert_not_called()
    conn.close.assert_called_once()


def test_sql_list_returns_empty_and_closes():
    repository, conn, cursor = fake_sql_repository()
    assert repository.list_scenarios('s1') == []
    cursor.execute.assert_called_once()
    conn.close.assert_called_once()


def test_sql_list_parses_valid_json():
    repository, conn, _ = fake_sql_repository([('A', 3.25, 6, '[[3, "A"]]', None)])
    result = repository.list_scenarios('s1')
    assert result == [{'name': 'A', 'projected_gpa': 3.25, 'added_credits': 6,
                       'items': [[3, 'A']], 'created_at': ''}]
    conn.close.assert_called_once()


def test_sql_list_handles_bad_or_missing_json():
    repository, _, _ = fake_sql_repository([
        ('A', 2.5, 3, 'not-json', None),
        ('B', 3.0, 0, None, '2026-12-19'),
    ])
    result = repository.list_scenarios('s1')
    assert [r['items'] for r in result] == [[], []]
    assert result[1]['created_at'] == '2026-12-19'


def test_sql_list_closes_when_query_fails():
    repository, conn, cursor = fake_sql_repository()
    cursor.execute.side_effect = RuntimeError('db error')
    with pytest.raises(RuntimeError, match='db error'):
        repository.list_scenarios('s1')
    conn.close.assert_called_once()


def test_sql_compare_missing_scenario():
    repository, _, _ = fake_sql_repository()
    with pytest.raises(KeyError, match='Both scenarios'):
        repository.compare_scenarios('s1', 'A', 'B')


@pytest.mark.parametrize('a,b,expected', [(3.0, 2.0, 'A'), (2.0, 3.0, 'B'), (2.0, 2.0, 'Tie')])
def test_sql_compare_outcomes(a, b, expected):
    repository, _, _ = fake_sql_repository([
        ('A', a, 3, '[]', None), ('B', b, 3, '[]', None),
    ])
    result = repository.compare_scenarios('s1', 'A', 'B')
    assert result['higher_scenario'] == expected
    assert result['gpa_difference'] == round(a - b, 2)
