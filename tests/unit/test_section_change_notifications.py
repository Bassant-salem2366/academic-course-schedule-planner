import pytest
from unittest.mock import Mock

from src.services.section_change_notifications import SectionChangeNotifier


CHANGES = {
    "room": {"old": "Room 101", "new": "Room 202"}
}

RECIPIENTS = [
    {"userID": 1, "universityEmail": "student1@example.com"},
    {"userID": 2, "universityEmail": "student2@example.com"}
]


def test_section_notifier_sends_to_each_student():
    recipients = Mock(return_value=RECIPIENTS)
    notify = Mock(return_value={"notificationID": 1})

    service = SectionChangeNotifier(recipients, notify)

    assert service(201, CHANGES) == 2
    recipients.assert_called_once_with(201)
    assert notify.call_count == 2

    message = notify.call_args.kwargs["message"]
    assert "Room 101" in message
    assert "Room 202" in message


def test_section_notifier_deduplicates_recipients():
    recipients = Mock(return_value=RECIPIENTS + RECIPIENTS)
    notify = Mock(return_value={"notificationID": 1})

    service = SectionChangeNotifier(recipients, notify)

    assert service(201, CHANGES) == 2
    assert notify.call_count == 2


def test_section_notifier_no_changes():
    recipients = Mock()
    notify = Mock()

    service = SectionChangeNotifier(recipients, notify)

    assert service(201, {}) == 0
    recipients.assert_not_called()
    notify.assert_not_called()


def test_section_notifier_no_recipients():
    recipients = Mock(return_value=[])
    notify = Mock()

    service = SectionChangeNotifier(recipients, notify)

    assert service(201, CHANGES) == 0
    notify.assert_not_called()


@pytest.mark.parametrize("failure", [
    RuntimeError("Database unavailable"),
    {"notificationID": None}
])
def test_section_notifier_continues_after_failure(failure):
    recipients = Mock(return_value=RECIPIENTS)

    notify = Mock(side_effect=[
        failure,
        {"notificationID": 2}
    ])

    service = SectionChangeNotifier(recipients, notify)

    with pytest.raises(RuntimeError):
        service(201, CHANGES)

    assert notify.call_count == 2


def test_section_notifier_formats_schedule():
    slots = [("Sunday", "09:00", "11:00")]

    assert SectionChangeNotifier.format_value(slots) == \
        "Sunday 09:00-11:00"

    assert SectionChangeNotifier.format_value([]) == "Not scheduled"
    assert SectionChangeNotifier.format_value(None) == "Not assigned"


def test_section_notifier_message_length():
    recipients = Mock(return_value=RECIPIENTS[:1])
    notify = Mock(return_value={"notificationID": 1})

    service = SectionChangeNotifier(recipients, notify)

    service(201, {"room": {"old": "A", "new": "B" * 2000}})

    assert len(notify.call_args.kwargs["message"]) <= 1000
