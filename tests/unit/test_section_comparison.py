import pytest

from datetime import time
from unittest.mock import Mock, patch

from src.app import app

from src.repositories.academic_repository import AcademicRepository

from src.services.section_comparison import (
    group_sections,
    compare_sections
)


def make_rows():

    return [
        Mock(
            sectionNo=101,
            instructor="Dr. Ahmed",
            room="Room 101",
            capacity=30,
            availableSeats=10,
            dayOfWeek="Sunday",
            startTime=time(9, 0),
            endTime=time(11, 0)
        ),

        Mock(
            sectionNo=101,
            instructor="Dr. Ahmed",
            room="Room 101",
            capacity=30,
            availableSeats=10,
            dayOfWeek="Tuesday",
            startTime=time(9, 0),
            endTime=time(11, 0)
        ),

        Mock(
            sectionNo=102,
            instructor="Dr. Ali",
            room="Room 202",
            capacity=25,
            availableSeats=0,
            dayOfWeek="Monday",
            startTime=time(12, 0),
            endTime=time(14, 0)
        )
    ]


@pytest.fixture
def comparison_setup():

    app.config["TESTING"] = True

    client = app.test_client()

    with client.session_transaction() as session:

        session["userID"] = 1
        session["role"] = "Student"

    repository = Mock(spec=AcademicRepository)

    repository.get_course_details.return_value = (
        Mock(
            code="CSAI203",
            title="Software Engineering",
            CourseStatus="Active"
        ),
        [],
        make_rows(),
        "Spring 2027"
    )

    with patch.dict(app.config, {
        "ACADEMIC_REPOSITORY": repository
    }):

        yield client, repository


# Service Tests

def test_group_sections():

    sections = group_sections(make_rows())

    assert len(sections) == 2

    assert len(sections[0]["schedule"]) == 2


def test_duplicate_slots():

    rows = make_rows()

    rows.append(rows[0])

    sections = group_sections(rows)

    assert len(sections[0]["schedule"]) == 2


def test_section_without_schedule():

    row = make_rows()[0]

    row.dayOfWeek = None
    row.startTime = None
    row.endTime = None

    sections = group_sections([row])

    assert sections[0]["schedule"] == []


def test_valid_comparison():

    sections = group_sections(make_rows())

    result, error = compare_sections(sections, 101, 102)

    assert error is None

    assert result[0]["instructor"] == "Dr. Ahmed"

    assert result[1]["available_seats"] == 0


def test_same_section():

    sections = group_sections(make_rows())

    result, error = compare_sections(sections, 101, 101)

    assert result is None
    assert error == "Select two different sections."


def test_missing_selection():

    sections = group_sections(make_rows())

    result, error = compare_sections(sections, 101, None)

    assert result is None
    assert error is not None


def test_invalid_section():

    sections = group_sections(make_rows())

    result, error = compare_sections(sections, 101, 999)

    assert result is None
    assert error is not None


# Controller Tests

def test_guest_forbidden():

    client = app.test_client()

    response = client.get("/courses/CSAI203/compare")

    assert response.status_code == 403


def test_missing_user():

    client = app.test_client()

    with client.session_transaction() as session:

        session["role"] = "Student"

    response = client.get("/courses/CSAI203/compare")

    assert response.status_code == 403


def test_comparison_page(comparison_setup):

    client, repository = comparison_setup

    response = client.get("/courses/CSAI203/compare")

    assert response.status_code == 200

    assert b"Compare Course Sections" in response.data

    assert b"Section 101" in response.data
    assert b"Section 102" in response.data


def test_comparison_result(comparison_setup):

    client, repository = comparison_setup

    response = client.get(
        "/courses/CSAI203/compare?first=101&second=102"
    )

    assert response.status_code == 200

    assert b"Dr. Ahmed" in response.data
    assert b"Dr. Ali" in response.data

    assert b"Room 101" in response.data
    assert b"Room 202" in response.data

    assert b"Full" in response.data


def test_invalid_selection(comparison_setup):

    client, repository = comparison_setup

    response = client.get(
        "/courses/CSAI203/compare?first=101&second=999"
    )

    assert response.status_code == 200

    assert b"Invalid section selection." in response.data


def test_course_not_found(comparison_setup):

    client, repository = comparison_setup

    repository.get_course_details.return_value = (
        None, [], [], None
    )

    response = client.get("/courses/CSAI999/compare")

    assert response.status_code == 404


def test_archived_course(comparison_setup):

    client, repository = comparison_setup

    repository.get_course_details.return_value = (
        Mock(CourseStatus="Archived"),
        [],
        [],
        None
    )

    response = client.get("/courses/CSAI203/compare")

    assert response.status_code == 404


def test_comparison_unavailable(comparison_setup):

    client, repository = comparison_setup

    repository.get_course_details.side_effect = (
        Exception("Service unavailable")
    )

    response = client.get("/courses/CSAI203/compare")

    assert response.status_code == 503