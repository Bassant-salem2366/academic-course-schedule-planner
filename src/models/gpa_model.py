from models.profile_model import get_completed_courses

GRADE_POINTS = {
    "A": 4.0, "A-": 3.7,
    "B+": 3.3, "B": 3.0, "B-": 2.7,
    "C+": 2.3, "C": 2.0, "C-": 1.7,
    "D+": 1.3, "D": 1.0,
    "F": 0.0,
}


def calculate_gpa_summary(student_no, expected_items=None):
    records = get_completed_courses(student_no)
    graded = [c for c in records if c["isLatest"] and c["grade"] in GRADE_POINTS]

    total_points = sum(GRADE_POINTS[c["grade"]] * c["creditHours"] for c in graded)
    total_credits = sum(c["creditHours"] for c in graded)
    cumulative_gpa = round(total_points / total_credits, 2) if total_credits > 0 else None

    semesters = {}
    for c in graded:
        sem = c["semester"]
        semesters.setdefault(sem, {"points": 0.0, "credits": 0})
        semesters[sem]["points"] += GRADE_POINTS[c["grade"]] * c["creditHours"]
        semesters[sem]["credits"] += c["creditHours"]

    semester_list = [
        {
            "semester": sem,
            "credits": data["credits"],
            "gpa": round(data["points"] / data["credits"], 2) if data["credits"] > 0 else 0.0,
        }
        for sem, data in semesters.items()
    ]

    projected_gpa = None
    if expected_items:
        exp_points = sum(GRADE_POINTS[g] * cr for cr, g in expected_items if g in GRADE_POINTS and cr > 0)
        exp_credits = sum(cr for cr, g in expected_items if g in GRADE_POINTS and cr > 0)
        if total_credits + exp_credits > 0:
            projected_gpa = round((total_points + exp_points) / (total_credits + exp_credits), 2)

    return {
        "cumulative_gpa": cumulative_gpa,
        "total_credits": total_credits,
        "semesters": semester_list,
        "projected_gpa": projected_gpa,
    }


def calculate_target_gpa(current_gpa, completed_credits, target_gpa, remaining_credits):
    """Calculate the average GPA required over remaining credits to reach target_gpa."""
    if remaining_credits <= 0:
        return {"status": "error", "message": "Remaining credits must be greater than 0."}
    if completed_credits < 0:
        return {"status": "error", "message": "Completed credits cannot be negative."}
    if not (0.0 <= target_gpa <= 4.0):
        return {"status": "error", "message": "Target GPA must be between 0.0 and 4.0."}
    if current_gpa is not None and not (0.0 <= current_gpa <= 4.0):
        return {"status": "error", "message": "Current GPA must be between 0.0 and 4.0."}

    current_points = (current_gpa or 0.0) * completed_credits
    total_credits = completed_credits + remaining_credits
    required_points = target_gpa * total_credits - current_points
    required_gpa = round(required_points / remaining_credits, 2)

    if required_gpa > 4.0:
        return {
            "status": "impossible",
            "required_gpa": required_gpa,
            "message": f"Target GPA {target_gpa:.2f} is not achievable (requires {required_gpa:.2f} > 4.00).",
        }
    if required_gpa <= 0.0:
        return {
            "status": "already_met",
            "required_gpa": 0.0,
            "message": f"You will meet target GPA {target_gpa:.2f} even with 0.00 in remaining credits.",
        }
    return {
        "status": "achievable",
        "required_gpa": required_gpa,
        "message": f"You need a {required_gpa:.2f} average over {remaining_credits} credits to reach {target_gpa:.2f}.",
    }