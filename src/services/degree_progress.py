
from src.services.prerequisites import get_passed_courses
from src.services.prerequisites import check_eligibility


def calculate_credit_progress(earned, required):

    remaining = max(0, required - earned)

    percentage = None

    if required > 0:
        percentage = min(100, round(earned / required * 100, 2))

    return {
        "earned": earned,
        "required": required,
        "remaining": remaining,
        "percentage": percentage
    }


def get_missing_chain(code, missing_rules, rules_by_course,
                      completed_courses, current_courses):

    chain = []
    visited = [code]
    pending = list(missing_rules)

    while pending:

        rule = pending.pop(0)

        required_code = rule.requiredCourseCode

        if required_code in visited:
            continue

        visited.append(required_code)
        chain.append(required_code)

        if required_code in rules_by_course:

            eligible, missing = check_eligibility(
                rules_by_course[required_code],
                completed_courses,
                current_courses
            )

            if not eligible:
                pending.extend(missing)

    return chain


def get_degree_progress(student, program_courses,
                        completed_courses, current_courses,
                        rules_by_course):

    passed_courses = get_passed_courses(completed_courses)

    courses = []

    for course in program_courses:

        code = course["code"]

        missing_rules = []
        missing_chain = []

        if code in passed_courses:

            status = "Completed"

        elif code in current_courses:

            status = "In Progress"

        elif code not in rules_by_course:

            status = "Unavailable"

        else:

            eligible, missing_rules = check_eligibility(
                rules_by_course[code],
                completed_courses,
                current_courses
            )

            if eligible:

                status = "Eligible"

            else:

                status = "Locked"

                missing_chain = get_missing_chain(
                    code,
                    missing_rules,
                    rules_by_course,
                    completed_courses,
                    current_courses
                )

        courses.append({
            "code": code,
            "title": course["title"],
            "creditHours": course["creditHours"],
            "status": status,
            "missing_rules": missing_rules,
            "missing_chain": missing_chain
        })

    credits = calculate_credit_progress(
        student["earnedCredits"],
        student["requiredCredits"]
    )

    return {
        "program": student["programName"],
        "courses": courses,
        "credits": credits
    }
