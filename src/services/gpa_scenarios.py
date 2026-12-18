from models.gpa_model import GRADE_POINTS


class GpaScenarioService:
    """Save, retrieve, and compare named GPA projection scenarios (FR-23)."""

    def __init__(self):
        self._scenarios = {}  # {student_no: {name: scenario_dict}}

    def save_scenario(self, student_no, name, current_gpa, completed_credits, expected_items):
        if not name or not name.strip():
            raise ValueError("Scenario name is required.")
        if completed_credits < 0:
            raise ValueError("Completed credits cannot be negative.")

        current_points = (current_gpa or 0.0) * completed_credits
        exp_points = 0.0
        exp_credits = 0
        for credits, grade in expected_items:
            if credits > 0 and grade in GRADE_POINTS:
                exp_points += GRADE_POINTS[grade] * credits
                exp_credits += credits

        total_credits = completed_credits + exp_credits
        projected_gpa = round((current_points + exp_points) / total_credits, 2) if total_credits > 0 else 0.0

        scenario = {
            "name": name.strip(),
            "projected_gpa": projected_gpa,
            "added_credits": exp_credits,
            "total_credits": total_credits,
            "items": list(expected_items),
        }
        self._scenarios.setdefault(student_no, {})[scenario["name"]] = scenario
        return scenario

    def list_scenarios(self, student_no):
        return list(self._scenarios.get(student_no, {}).values())

    def compare_scenarios(self, student_no, name_a, name_b):
        student_map = self._scenarios.get(student_no, {})
        if name_a not in student_map or name_b not in student_map:
            raise KeyError("Both scenarios must be saved before comparing.")

        a = student_map[name_a]
        b = student_map[name_b]
        diff = round(a["projected_gpa"] - b["projected_gpa"], 2)
        if diff > 0:
            better = a["name"]
        elif diff < 0:
            better = b["name"]
        else:
            better = "Tie"

        return {
            "scenario_a": a,
            "scenario_b": b,
            "gpa_difference": diff,
            "higher_scenario": better,
        }