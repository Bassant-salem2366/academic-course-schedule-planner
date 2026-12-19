import json

from db import get_connection
from models.gpa_model import GRADE_POINTS


def _compute_projection(current_gpa, completed_credits, expected_items):
    if completed_credits < 0:
        raise ValueError("Completed credits cannot be negative.")

    current_points = (current_gpa or 0.0) * completed_credits
    exp_points = 0.0
    exp_credits = 0
    clean_items = []
    for credits, grade in expected_items:
        if credits > 0 and grade in GRADE_POINTS:
            exp_points += GRADE_POINTS[grade] * credits
            exp_credits += credits
            clean_items.append([int(credits), grade])

    total_credits = completed_credits + exp_credits
    projected_gpa = round((current_points + exp_points) / total_credits, 2) if total_credits > 0 else 0.0
    return projected_gpa, exp_credits, total_credits, clean_items


class GpaScenarioService:
    """Save, retrieve, and compare named GPA projection scenarios (FR-23)."""

    def __init__(self):
        self._scenarios = {}  # {student_no: {name: scenario_dict}}

    def save_scenario(self, student_no, name, current_gpa, completed_credits, expected_items):
        if not name or not name.strip():
            raise ValueError("Scenario name is required.")
        projected_gpa, exp_credits, total_credits, clean_items = _compute_projection(
            current_gpa, completed_credits, expected_items
        )
        scenario = {
            "name": name.strip(),
            "projected_gpa": projected_gpa,
            "added_credits": exp_credits,
            "total_credits": total_credits,
            "items": [tuple(x) for x in clean_items],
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


class SqlGpaScenarioRepository:
    """SQL Server persistence for saved GPA scenarios (dbo.GpaScenarios)."""

    def __init__(self, connection_factory=None):
        self._get_connection = connection_factory or get_connection

    def save_scenario(self, student_no, name, current_gpa, completed_credits, expected_items):
        if not name or not name.strip():
            raise ValueError("Scenario name is required.")
        clean_name = name.strip()
        projected_gpa, exp_credits, total_credits, clean_items = _compute_projection(
            current_gpa, completed_credits, expected_items
        )
        items_json = json.dumps(clean_items)

        conn = self._get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                IF EXISTS (
                    SELECT 1 FROM dbo.GpaScenarios
                    WHERE studentNO = ? AND scenarioName = ?
                )
                    UPDATE dbo.GpaScenarios
                    SET projectedGPA = ?, addedCredits = ?, itemsJson = ?, createdAt = GETDATE()
                    WHERE studentNO = ? AND scenarioName = ?
                ELSE
                    INSERT INTO dbo.GpaScenarios (studentNO, scenarioName, projectedGPA, addedCredits, itemsJson)
                    VALUES (?, ?, ?, ?, ?)
                """,
                (
                    student_no, clean_name,
                    projected_gpa, exp_credits, items_json, student_no, clean_name,
                    student_no, clean_name, projected_gpa, exp_credits, items_json,
                ),
            )
            conn.commit()
        finally:
            conn.close()

        return {
            "name": clean_name,
            "projected_gpa": projected_gpa,
            "added_credits": exp_credits,
            "total_credits": total_credits,
            "items": [tuple(x) for x in clean_items],
        }

    def list_scenarios(self, student_no):
        conn = self._get_connection()
        try:
            cur = conn.cursor()
            cur.execute(
                """
                SELECT scenarioName, projectedGPA, addedCredits, itemsJson, createdAt
                FROM dbo.GpaScenarios
                WHERE studentNO = ?
                ORDER BY createdAt DESC
                """,
                (student_no,),
            )
            rows = cur.fetchall()
        finally:
            conn.close()

        results = []
        for r in rows:
            try:
                items = json.loads(r[3]) if r[3] else []
            except ValueError:
                items = []
            results.append({
                "name": r[0],
                "projected_gpa": float(r[1]),
                "added_credits": int(r[2]),
                "items": items,
                "created_at": str(r[4]) if r[4] else "",
            })
        return results

    def compare_scenarios(self, student_no, name_a, name_b):
        scenarios = {s["name"]: s for s in self.list_scenarios(student_no)}
        if name_a not in scenarios or name_b not in scenarios:
            raise KeyError("Both scenarios must be saved before comparing.")

        a = scenarios[name_a]
        b = scenarios[name_b]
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