"""GPA and profile controller/model tests without a live database."""
import importlib
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
from flask import Blueprint, Flask

ROOT = Path(__file__).resolve().parents[2]
SRC = ROOT / 'src'
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

gpa = importlib.import_module('controllers.gpa_controller')
profile = importlib.import_module('controllers.profile_controller')
profile_model = importlib.import_module('models.profile_model')


@pytest.fixture
def client(monkeypatch):
    app = Flask(__name__)
    app.secret_key = 'test-secret'
    app.testing = True
    auth = Blueprint('auth', __name__)

    @auth.route('/login')
    def login():
        return 'login'

    app.register_blueprint(auth)
    app.register_blueprint(gpa.gpa_bp)
    app.register_blueprint(profile.profile_bp)
    monkeypatch.setattr(gpa, 'render_template', lambda template, **kwargs: kwargs)
    monkeypatch.setattr(profile, 'render_template', lambda template, **kwargs: kwargs)
    # Flask cannot return a dict containing arbitrary objects; use an adapter.
    from flask import jsonify
    def fake_render(template, **kwargs):
        return jsonify({
            'template': template,
            'message': kwargs.get('message'),
            'error': kwargs.get('error'),
            'scenario_message': kwargs.get('scenario_message'),
            'scenario_error': kwargs.get('scenario_error'),
            'target_result': kwargs.get('target_result'),
            'comparison': kwargs.get('comparison'),
            'summary': kwargs.get('summary'),
            'courses': kwargs.get('courses'),
        })
    monkeypatch.setattr(gpa, 'render_template', fake_render)
    monkeypatch.setattr(profile, 'render_template', fake_render)
    monkeypatch.setattr(gpa, 'get_student_profile', lambda uid: {'studentNO': 123, 'userID': uid})
    monkeypatch.setattr(profile, 'get_student_profile', lambda uid: {'studentNO': 123, 'userID': uid})
    monkeypatch.setattr(profile, 'get_completed_courses', lambda no: [])
    monkeypatch.setattr(gpa, 'calculate_gpa_summary', lambda no, *args: {'cumulative_gpa': 2.5, 'total_credits': 30})
    repo = Mock()
    repo.list_scenarios.return_value = []
    monkeypatch.setattr(gpa, 'scenario_repo', repo)
    c = app.test_client()
    with c.session_transaction() as s:
        s['role'] = 'Student'
        s['userID'] = 7
    return c, repo


def test_gpa_get(client):
    c, repo = client
    response = c.get('/student/gpa')
    assert response.status_code == 200
    assert response.json['summary']['total_credits'] == 30
    repo.list_scenarios.assert_called_once_with(123)


def test_gpa_unauthorized(client):
    c, _ = client
    with c.session_transaction() as s:
        s['role'] = 'Admin'
    assert c.get('/student/gpa').status_code == 302


def test_gpa_target_valid(client, monkeypatch):
    c, _ = client
    fn = Mock(return_value={'status': 'ok'})
    monkeypatch.setattr(gpa, 'calculate_target_gpa', fn)
    response = c.post('/student/gpa', data={'action': 'target', 'target_gpa': '3.1', 'remaining_credits': '20'})
    assert response.json['target_result']['status'] == 'ok'
    fn.assert_called_once_with(2.5, 30, 3.1, 20)


@pytest.mark.parametrize('data', [
    {'target_gpa': 'invalid', 'remaining_credits': '10'},
    {'target_gpa': '3.0', 'remaining_credits': 'invalid'},
])
def test_gpa_target_invalid(client, data):
    c, _ = client
    response = c.post('/student/gpa', data={'action': 'target', **data})
    assert response.json['target_result']['status'] == 'error'


def test_gpa_save_scenario(client):
    c, repo = client
    repo.save_scenario.return_value = {'name': 'Plan', 'projected_gpa': 3.0}
    response = c.post('/student/gpa', data={
        'action': 'save_scenario', 'scenario_name': ' Plan ',
        'exp_credits': ['3', 'bad', '', '2'], 'exp_grade': ['A', 'A', 'A', 'invalid'],
    })
    assert 'Saved scenario' in response.json['scenario_message']
    repo.save_scenario.assert_called_once_with(123, 'Plan', 2.5, 30, [(3, 'A')])


def test_gpa_save_scenario_validation_error(client):
    c, repo = client
    repo.save_scenario.side_effect = ValueError('Missing name')
    response = c.post('/student/gpa', data={'action': 'save_scenario'})
    assert response.json['scenario_error'] == 'Missing name'


def test_gpa_compare_success(client):
    c, repo = client
    repo.compare_scenarios.return_value = {'higher_scenario': 'A'}
    response = c.post('/student/gpa', data={'action': 'compare_scenarios', 'scenario_a': 'A', 'scenario_b': 'B'})
    assert response.json['comparison']['higher_scenario'] == 'A'
    repo.compare_scenarios.assert_called_once_with(123, 'A', 'B')


def test_gpa_compare_missing(client):
    c, repo = client
    repo.compare_scenarios.side_effect = KeyError('Missing scenario')
    response = c.post('/student/gpa', data={'action': 'compare_scenarios'})
    assert 'Missing scenario' in response.json['scenario_error']


def test_gpa_projection_items(client, monkeypatch):
    c, _ = client
    fn = Mock(return_value={'cumulative_gpa': 3.0, 'total_credits': 35})
    monkeypatch.setattr(gpa, 'calculate_gpa_summary', fn)
    response = c.post('/student/gpa', data={
        'action': 'calculate', 'exp_credits': ['3', 'oops', '', '2'],
        'exp_grade': ['A', 'A', 'A', 'invalid'],
    })
    assert response.status_code == 200
    fn.assert_called_once_with(123, [(3, 'A')])


def test_profile_unauthorized(client):
    c, _ = client
    with c.session_transaction() as s:
        s['role'] = 'Admin'
    assert c.get('/student/profile').status_code == 302


def test_profile_get(client):
    c, _ = client
    assert c.get('/student/profile').json['courses'] == []


def test_profile_update_success(client, monkeypatch):
    c, _ = client
    fn = Mock(return_value=None)
    monkeypatch.setattr(profile, 'update_student_profile', fn)
    response = c.post('/student/profile', data={'action': 'update_profile', 'fullName': ' Student ', 'level': '3'})
    assert response.json['message'] == 'Profile updated successfully.'
    fn.assert_called_once_with(7, 'Student', 3)
    with c.session_transaction() as s:
        assert s['fullName'] == 'Student'


def test_profile_update_failure(client, monkeypatch):
    c, _ = client
    monkeypatch.setattr(profile, 'update_student_profile', lambda *args: 'Invalid profile')
    response = c.post('/student/profile', data={'action': 'update_profile', 'fullName': '', 'level': '1'})
    assert response.json['error'] == 'Invalid profile'


def test_profile_add_course(client, monkeypatch):
    c, _ = client
    fn = Mock(return_value=('Added', None))
    monkeypatch.setattr(profile, 'add_completed_course', fn)
    response = c.post('/student/profile', data={
        'action': 'add_course', 'courseCode': 'CS101', 'creditHours': '3',
        'grade': 'A', 'semester': 'Fall',
    })
    assert response.json['message'] == 'Added'
    fn.assert_called_once_with(123, 'CS101', 3, 'A', 'Fall')


@pytest.fixture
def db(monkeypatch):
    conn = Mock()
    cursor = conn.cursor.return_value
    factory = Mock(return_value=conn)
    monkeypatch.setattr(profile_model, 'get_connection', factory)
    return conn, cursor, factory


def test_model_profile_found(db):
    conn, cursor, _ = db
    cursor.fetchone.return_value = (7, 'Student', 's@example.com', 123, 2, 30, 'Good', 'SWE', 140)
    result = profile_model.get_student_profile(7)
    assert result['studentNO'] == 123
    assert result['programName'] == 'SWE'
    conn.close.assert_called_once()


def test_model_profile_missing(db):
    _, cursor, _ = db
    cursor.fetchone.return_value = None
    assert profile_model.get_student_profile(7) is None


@pytest.mark.parametrize('name,level', [('', 2), ('Student', 0), ('Student', 6)])
def test_model_profile_update_invalid(db, name, level):
    _, _, factory = db
    assert profile_model.update_student_profile(7, name, level) is not None
    factory.assert_not_called()


def test_model_profile_update_success(db):
    conn, cursor, _ = db
    assert profile_model.update_student_profile(7, 'Student', 3) is None
    assert cursor.execute.call_count == 2
    conn.commit.assert_called_once()
    conn.close.assert_called_once()


def test_model_completed_courses_latest(db):
    _, cursor, _ = db
    cursor.fetchall.return_value = [
        (3, 'cs101', 3, 'A', 'Fall', '2026'),
        (2, 'CS101', 3, 'F', 'Spring', '2025'),
        (1, 'MATH', 4, 'B', 'Fall', '2025'),
    ]
    result = profile_model.get_completed_courses(123)
    assert [r['isLatest'] for r in result] == [True, False, True]
    assert result[0]['courseCode'] == 'CS101'


@pytest.mark.parametrize('code,credits,grade,semester', [
    ('', 3, 'A', 'Fall'), ('CS101', 0, 'A', 'Fall'),
    ('CS101', 3, 'Z', 'Fall'), ('CS101', 3, 'A', ''),
])
def test_model_add_course_invalid(db, code, credits, grade, semester):
    _, _, factory = db
    _, error = profile_model.add_completed_course(123, code, credits, grade, semester)
    assert error is not None
    factory.assert_not_called()


@pytest.mark.parametrize('repeat', [False, True])
def test_model_add_course_success(db, monkeypatch, repeat):
    conn, cursor, factory = db
    cursor.fetchone.return_value = (1 if repeat else 0,)
    monkeypatch.setattr(profile_model, 'get_completed_courses', lambda no: [
        {'creditHours': 3, 'grade': 'A', 'isLatest': True},
        {'creditHours': 4, 'grade': 'F', 'isLatest': True},
        {'creditHours': 2, 'grade': 'W', 'isLatest': True},
        {'creditHours': 3, 'grade': 'B', 'isLatest': False},
    ])
    message, error = profile_model.add_completed_course(123, ' cs101 ', 3, 'A', ' Fall ')
    assert error is None
    assert ('repeat' in message) == repeat
    assert factory.call_count == 2
    assert conn.commit.call_count == 2
    assert any(call.args[1] == (3, 123) for call in cursor.execute.call_args_list if 'UPDATE Students' in call.args[0])
