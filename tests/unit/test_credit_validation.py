import pytest
from unittest.mock import Mock

from src.app import app
from controllers.ScheduleController import ScheduleController
from models.RegistrationPolicy import RegistrationPolicy


@pytest.mark.parametrize("credits, expected", [
    (9, False),
    (12, True),
    (15, True),
    (18, True),
    (21, False),
])
def test_default_credit_limits(credits, expected):

    valid, message = RegistrationPolicy().validate_credits(credits)

    assert valid == expected


def test_missing_credit_message():

    valid, message = RegistrationPolicy().validate_credits(9)

    assert valid is False
    assert "Add at least 3 credit hour(s)" in message


def test_excess_credit_message():

    valid, message = RegistrationPolicy().validate_credits(22)

    assert valid is False
    assert "Remove at least 4 credit hour(s)" in message


def test_controller_uses_default_policy():

    draft = Mock()
    draft.total_credits.return_value = 9

    result = ScheduleController().validate_credit_hours(draft)

    assert result["valid"] is False
    assert result["total_credits"] == 9


def test_controller_respects_custom_policy():

    draft = Mock()
    draft.total_credits.return_value = 9

    controller = ScheduleController(
        policy=RegistrationPolicy(min_credits=9, max_credits=21)
    )

    assert controller.validate_credit_hours(draft)["valid"] is True


def test_explicit_policy_overrides_controller_policy():

    draft = Mock()
    draft.total_credits.return_value = 22

    controller = ScheduleController(
        policy=RegistrationPolicy(min_credits=12, max_credits=18)
    )

    custom = RegistrationPolicy(min_credits=9, max_credits=24)

    assert controller.validate_credit_hours(draft, policy=custom)["valid"] is True
