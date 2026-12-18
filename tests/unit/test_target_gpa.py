import sys
import os

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))

from models.gpa_model import calculate_target_gpa


def test_target_gpa_achievable():
    result = calculate_target_gpa(current_gpa=3.0, completed_credits=60, target_gpa=3.3, remaining_credits=30)
    assert result["status"] == "achievable"
    assert result["required_gpa"] == 3.9


def test_target_gpa_impossible():
    result = calculate_target_gpa(current_gpa=2.0, completed_credits=90, target_gpa=3.5, remaining_credits=30)
    assert result["status"] == "impossible"
    assert result["required_gpa"] > 4.0


def test_target_gpa_already_met():
    result = calculate_target_gpa(current_gpa=3.8, completed_credits=90, target_gpa=2.0, remaining_credits=30)
    assert result["status"] == "already_met"
    assert result["required_gpa"] == 0.0


def test_target_gpa_invalid_inputs():
    assert calculate_target_gpa(3.0, 60, 4.5, 30)["status"] == "error"
    assert calculate_target_gpa(3.0, 60, 3.5, 0)["status"] == "error"
    assert calculate_target_gpa(3.0, -5, 3.5, 30)["status"] == "error"