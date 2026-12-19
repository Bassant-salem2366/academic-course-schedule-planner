from unittest.mock import Mock

import pytest

from models.ScheduleDraft import ScheduleDraft
from models.CourseSection import CourseSection


def make_section(section_id="S1", capacity=3, enrolled=0):
    return CourseSection(
        section_id, "CS101", "Programming", 3,
        "Monday", "09:00", "10:00", capacity, enrolled
    )


def test_draft_add_duplicate_and_invalid():
    draft = ScheduleDraft(101)
    section = make_section()

    assert draft.add_section(None) is False
    assert draft.add_section(section) is True
    assert draft.add_section(section) is False
    assert draft.has_section("S1") is True
    assert draft.has_section("S2") is False
    assert draft.section_ids() == ["S1"]
    assert draft.count() == 1
    assert draft.total_credits() == 3


def test_draft_add_sections_and_remove():
    draft = ScheduleDraft(101)
    first = make_section("S1")
    second = make_section("S2")

    result = draft.add_sections([first, first, second, None])

    assert result == {
        "added": ["S1", "S2"],
        "skipped": ["S1", None],
    }
    assert draft.remove_section("missing") is None
    assert draft.remove_section("S1") is first
    assert draft.section_ids() == ["S2"]

    draft.clear()
    assert draft.count() == 0


def test_draft_database_operations_use_cursor():
    draft = ScheduleDraft(101)
    cursor = Mock()

    draft.add_section_to_db(cursor, "S1")
    sql, params = cursor.execute.call_args.args
    assert "IF NOT EXISTS" in sql
    assert params == (101, "S1", 101, "S1")

    draft.remove_section_from_db(cursor, "S1")
    sql, params = cursor.execute.call_args.args
    assert "DELETE FROM ScheduleDraft" in sql
    assert params == (101, "S1")

    draft.clear_db(cursor)
    sql, params = cursor.execute.call_args.args
    assert "DELETE FROM ScheduleDraft" in sql
    assert params == (101,)


def test_section_available_seats_and_occupancy():
    section = make_section(capacity=4, enrolled=1)

    assert section.seats_remaining() == 3
    assert section.available_seats == 3
    assert section.has_available_seat()
    assert not section.is_full()
    assert section.occupancy_ratio() == 0.25
    assert section.can_enroll_or_waitlist() == "enrolled"


def test_section_full_and_waitlist():
    section = make_section(capacity=2, enrolled=2)

    assert section.seats_remaining() == 0
    assert section.is_full()
    assert section.can_enroll_or_waitlist() == "waitlist"

    with pytest.raises(ValueError, match="No seats available"):
        section.reserve_seat()


def test_section_reserve_and_release():
    section = make_section(capacity=2)

    section.reserve_seat()
    assert section.enrolled_count == 1

    section.release_seat()
    section.release_seat()
    assert section.enrolled_count == 0


def test_section_zero_capacity_and_null_values():
    section = make_section(capacity=0)

    assert section.occupancy_ratio() == 1.0
    assert section.is_full()

    section = make_section(capacity=None, enrolled=None)
    assert section.capacity == 0
    assert section.enrolled_count == 0
