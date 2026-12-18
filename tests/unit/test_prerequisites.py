 
from unittest.mock import Mock

from src.services.prerequisites import (
    get_passed_courses,
    check_grade,
    check_prerequisite,
    check_eligibility
)


def make_rule(code, grade, rule_type, group):

    return Mock(
        requiredCourseCode=code,
        minimumGrade=grade,
        ruleType=rule_type,
        groupNo=group
    )


def test_passed_courses():

    courses = [
        {"courseCode": "CSAI101", "grade": "B", "isLatest": True},
        {"courseCode": "PHYS104", "grade": "F", "isLatest": True},
        {"courseCode": "MATH105", "grade": "A", "isLatest": False}
    ]

    result = get_passed_courses(courses)

    assert result == {"CSAI101": "B"}


def test_minimum_grade():

    assert check_grade("B", "C") == True
    assert check_grade("D", "B") == False


def test_prerequisite_passed():

    passed = {"CSAI101": "B"}

    assert check_prerequisite("CSAI101", "C", passed) == True


def test_prerequisite_missing():

    rule = make_rule("CSAI101", "D", "Prerequisite", 1)

    eligible, missing = check_eligibility([rule], [])

    assert eligible == False
    assert missing == [rule]


def test_no_prerequisites():

    eligible, missing = check_eligibility([], [])

    assert eligible == True
    assert missing == []


def test_requirements_in_same_group():

    rule1 = make_rule("CSAI101", "D", "Prerequisite", 1)
    rule2 = make_rule("MATH105", "D", "Prerequisite", 1)

    courses = [
        {"courseCode": "CSAI101", "grade": "B", "isLatest": True}
    ]

    eligible, missing = check_eligibility([rule1, rule2], courses)

    assert eligible == False
    assert missing == [rule2]


def test_alternative_groups():

    rule1 = make_rule("CSAI101", "D", "Prerequisite", 1)
    rule2 = make_rule("MATH105", "D", "Prerequisite", 2)

    courses = [
        {"courseCode": "MATH105", "grade": "A", "isLatest": True}
    ]

    eligible, missing = check_eligibility([rule1, rule2], courses)

    assert eligible == True
    assert missing == []


def test_corequisite():

    rule = make_rule("MATH105", None, "Corequisite", 1)

    current_courses = ["MATH105"]

    eligible, missing = check_eligibility(
        [rule], [], current_courses
    )

    assert eligible == True
    assert missing == []
