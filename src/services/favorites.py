import re


def validate_course_code(value):

    code = value.strip().upper()

    if not re.fullmatch(
        r"[A-Z0-9][A-Z0-9-]{0,99}",
        code
    ):

        return None

    return code


def is_favorite(favorites, course_code):

    for course in favorites:

        if course["code"] == course_code:

            return True

    return False