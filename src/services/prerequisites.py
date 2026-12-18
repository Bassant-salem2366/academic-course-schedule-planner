
def get_passed_courses(completed_courses):

    passed_courses = {}

    for course in completed_courses:

        if course["isLatest"]:

            grade = course["grade"]

            if grade in ("A", "A-", "B+", "B", "B-",
                         "C+", "C", "C-", "D+", "D"):

                code = course["courseCode"]

                passed_courses[code] = grade

    return passed_courses


def check_grade(grade, minimum_grade):

    grades = ["D", "D+", "C-", "C", "C+",
              "B-", "B", "B+", "A-", "A"]

    if grade not in grades:
        return False

    if minimum_grade is None:
        return True

    if minimum_grade not in grades:
        return False

    return grades.index(grade) >= grades.index(minimum_grade)


def check_prerequisite(required_code, minimum_grade, passed_courses):

    if required_code not in passed_courses:
        return False

    grade = passed_courses[required_code]

    return check_grade(grade, minimum_grade)


def check_corequisite(required_code, minimum_grade,
                      passed_courses, current_courses):

    if check_prerequisite(required_code, minimum_grade, passed_courses):
        return True

    if minimum_grade is None and required_code in current_courses:
        return True

    return False


def check_rule(rule, passed_courses, current_courses):

    if rule.ruleType == "Prerequisite":

        return check_prerequisite(
            rule.requiredCourseCode,
            rule.minimumGrade,
            passed_courses
        )

    if rule.ruleType == "Corequisite":

        return check_corequisite(
            rule.requiredCourseCode,
            rule.minimumGrade,
            passed_courses,
            current_courses
        )

    return False


def check_eligibility(prerequisites, completed_courses,
                      current_courses=None):

    if current_courses is None:
        current_courses = []

    passed_courses = get_passed_courses(completed_courses)

    if not prerequisites:
        return True, []

    groups = {}

    for rule in prerequisites:

        if rule.groupNo not in groups:
            groups[rule.groupNo] = []

        groups[rule.groupNo].append(rule)

    missing_rules = []

    for group in groups.values():

        group_missing = []

        for rule in group:

            if not check_rule(rule, passed_courses, current_courses):
                group_missing.append(rule)

        if not group_missing:
            return True, []

        missing_rules.extend(group_missing)

    return False, missing_rules
