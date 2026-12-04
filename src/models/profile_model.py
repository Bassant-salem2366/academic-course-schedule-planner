from models.db_helper import get_connection

VALID_GRADES = ["A", "A-", "B+", "B", "B-", "C+", "C", "C-", "D+", "D", "F", "W", "I"]

def get_student_profile(user_id):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT u.userID, u.fullName, u.universityEmail,
                  s.studentNO, s.level, s.earnedCredits, s.academicStanding,
                  p.name AS programName, p.requiredCredits
           FROM Users u
           JOIN Students s ON u.userID = s.userID
           JOIN Programs p ON s.programID = p.programID
           WHERE u.userID = ?""",
        (user_id,),
    )
    row = cur.fetchone()
    conn.close()
    if not row:
        return None
    return {
        "userID": row[0], "fullName": row[1], "universityEmail": row[2],
        "studentNO": row[3], "level": row[4], "earnedCredits": row[5],
        "academicStanding": row[6], "programName": row[7], "requiredCredits": row[8],
    }

def update_student_profile(user_id, full_name, level):
    if not full_name or level < 1 or level > 5:
        return "Invalid name or academic level."
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE Users SET fullName = ? WHERE userID = ?", (full_name, user_id))
    cur.execute("UPDATE Students SET level = ? WHERE userID = ?", (level, user_id))
    conn.commit()
    conn.close()
    return None

def get_completed_courses(student_no):
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT recordID, courseCode, creditHours, grade, semester, recordedAt
           FROM CompletedCourses
           WHERE studentNO = ?
           ORDER BY recordedAt DESC, recordID DESC""",
        (student_no,),
    )
    rows = cur.fetchall()
    conn.close()

    seen = set()
    courses = []
    for r in rows:
        code = r[1].upper()
        is_latest = code not in seen
        seen.add(code)
        courses.append({
            "recordID": r[0], "courseCode": code, "creditHours": r[2],
            "grade": r[3], "semester": r[4], "isLatest": is_latest,
        })
    return courses

def add_completed_course(student_no, course_code, credit_hours, grade, semester):
    code = course_code.strip().upper()
    if not code or grade not in VALID_GRADES or credit_hours <= 0 or not semester.strip():
        return None, "Please enter valid course code, credit hours, grade, and semester."

    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "SELECT COUNT(*) FROM CompletedCourses WHERE studentNO = ? AND UPPER(courseCode) = ?",
        (student_no, code),
    )
    is_repeat = cur.fetchone()[0] > 0

    cur.execute(
        """INSERT INTO CompletedCourses (studentNO, courseCode, creditHours, grade, semester)
           VALUES (?, ?, ?, ?, ?)""",
        (student_no, code, credit_hours, grade, semester.strip()),
    )
    conn.commit()
    conn.close()

    all_courses = get_completed_courses(student_no)
    earned = sum(
        c["creditHours"] for c in all_courses
        if c["isLatest"] and c["grade"] not in ("W", "I", "F")
    )
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("UPDATE Students SET earnedCredits = ? WHERE studentNO = ?", (earned, student_no))
    conn.commit()
    conn.close()

    msg = f"{code} added as a repeat (latest grade counts)." if is_repeat else f"{code} added to your academic record."
    return msg, None