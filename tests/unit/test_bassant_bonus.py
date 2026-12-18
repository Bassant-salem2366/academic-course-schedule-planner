import os
import sys
import pytest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "src")))

from services.email_adapter import InMemoryEmailAdapter
from services.gpa_scenarios import GpaScenarioService


def test_in_memory_email_adapter_records_sent_message():
    adapter = InMemoryEmailAdapter(should_succeed=True)
    ok = adapter.send("s-bassant.meselhy@zewailcity.edu.eg", "Activation", "Welcome!")
    assert ok is True
    assert len(adapter.sent_messages) == 1
    assert adapter.sent_messages[0]["subject"] == "Activation"


def test_in_memory_email_adapter_failure_mode():
    adapter = InMemoryEmailAdapter(should_succeed=False)
    assert adapter.send("s-bassant.meselhy@zewailcity.edu.eg", "Test", "Body") is False
    assert adapter.sent_messages == []


def test_gpa_scenarios_save_and_compare():
    service = GpaScenarioService()
    service.save_scenario(202507533, "Plan A", 3.0, 60, [(3, "A"), (3, "A")])
    service.save_scenario(202507533, "Plan B", 3.0, 60, [(3, "B"), (3, "B")])

    comparison = service.compare_scenarios(202507533, "Plan A", "Plan B")
    assert comparison["higher_scenario"] == "Plan A"
    assert comparison["gpa_difference"] > 0


def test_gpa_scenarios_missing_raises_key_error():
    service = GpaScenarioService()
    service.save_scenario(202507533, "Only One", 3.2, 45, [(3, "A-")])
    with pytest.raises(KeyError):
        service.compare_scenarios(202507533, "Only One", "Does Not Exist")