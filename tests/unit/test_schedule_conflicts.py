from src.app import app
from controllers.ScheduleController import ScheduleController
from models.CourseSection import CourseSection


def make_section(section_id, code, day, start, end, enrolled=0):

    return CourseSection(
        section_id, code, code, 3,
        day, start, end,
        capacity=30,
        enrolled_count=enrolled
    )


def test_time_conflict():

    controller = ScheduleController()

    math = make_section(
        "M1", "MATH101", "Sunday", "09:00", "11:00"
    )

    physics = make_section(
        "P1", "PHYS104", "Sunday", "10:00", "12:00"
    )

    assert len(controller.detect_time_conflicts(
        [math, physics]
    )) == 1


def test_alternative_section():

    controller = ScheduleController()

    math = make_section(
        "M1", "MATH101", "Sunday", "09:00", "11:00"
    )

    selected = make_section(
        "P1", "PHYS104", "Sunday", "10:00", "12:00"
    )

    alternative = make_section(
        "P2", "PHYS104", "Sunday", "12:00", "14:00"
    )

    assert controller.suggest_alternative_sections(
        selected, [math], [alternative]
    ) == ["P2"]


def test_full_section():

    controller = ScheduleController()

    selected = make_section(
        "P1", "PHYS104", "Sunday", "10:00", "12:00"
    )

    full = make_section(
        "P2", "PHYS104", "Monday", "09:00", "11:00",
        enrolled=30
    )

    assert controller.suggest_alternative_sections(
        selected, [], [full]
    ) == []


def test_different_course():

    controller = ScheduleController()

    selected = make_section(
        "P1", "PHYS104", "Sunday", "10:00", "12:00"
    )

    different = make_section(
        "M1", "MATH101", "Monday", "09:00", "11:00"
    )

    assert controller.suggest_alternative_sections(
        selected, [], [different]
    ) == []


def test_multiple_time_slots():

    controller = ScheduleController()

    selected = make_section(
        "P1", "PHYS104", "Sunday", "10:00", "12:00"
    )

    math = make_section(
        "M1", "MATH101", "Sunday", "09:00", "11:00"
    )

    candidates = [
        make_section(
            "P2", "PHYS104", "Monday", "09:00", "11:00"
        ),
        make_section(
            "P2", "PHYS104", "Sunday", "10:00", "12:00"
        )
    ]

    assert controller.suggest_alternative_sections(
        selected, [math], candidates
    ) == []
