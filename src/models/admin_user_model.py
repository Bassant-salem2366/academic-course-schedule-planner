import secrets
from werkzeug.security import generate_password_hash
from models.db_helper import get_connection


def search_users(query=""):
    conn = get_connection()
    cur = conn.cursor()
    if query.strip():
        like = f"%{query.strip()}%"
        cur.execute(
            """SELECT userID, fullName, universityEmail, role, accountStatus
               FROM Users
               WHERE fullName LIKE ? OR universityEmail LIKE ? OR CAST(userID AS VARCHAR) LIKE ?
               ORDER BY userID""",
            (like, like, like),
        )
    else:
        cur.execute("SELECT userID, fullName, universityEmail, role, accountStatus FROM Users ORDER BY userID")

    rows = cur.fetchall()
    conn.close()
    return [
        {
            "userID": r[0], "fullName": r[1], "universityEmail": r[2],
            "role": r[3], "accountStatus": r[4],
        }
        for r in rows
    ]


def _active_admin_count(cur):
    cur.execute("SELECT COUNT(*) FROM Users WHERE role = 'Administrator' AND accountStatus = 'Active'")
    return cur.fetchone()[0]


def update_user_status(target_id, new_status):
    if new_status not in ("Active", "Deactivated"):
        return None, "Invalid status."
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT role, accountStatus FROM Users WHERE userID = ?", (target_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None, "User not found."

    role, current_status = row
    if role == "Administrator" and current_status == "Active" and new_status == "Deactivated":
        if _active_admin_count(cur) <= 1:
            conn.close()
            return None, "Cannot deactivate the last active administrator account."

    cur.execute(
        "UPDATE Users SET accountStatus = ?, failedAttempts = 0, lockedUntil = NULL WHERE userID = ?",
        (new_status, target_id),
    )
    conn.commit()
    conn.close()
    return f"User {target_id} status updated to {new_status}.", None


def update_user_role(target_id, new_role):
    if new_role not in ("Student", "Administrator"):
        return None, "Invalid role."
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT role, accountStatus FROM Users WHERE userID = ?", (target_id,))
    row = cur.fetchone()
    if not row:
        conn.close()
        return None, "User not found."

    current_role, status = row
    if current_role == "Administrator" and status == "Active" and new_role != "Administrator":
        if _active_admin_count(cur) <= 1:
            conn.close()
            return None, "Cannot demote the last active administrator account."

    cur.execute("UPDATE Users SET role = ? WHERE userID = ?", (new_role, target_id))
    conn.commit()
    conn.close()
    return f"User {target_id} role changed to {new_role}.", None


def trigger_password_reset(target_id, temp_password=None):
    generated_pw = temp_password or secrets.token_urlsafe(9)
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        "UPDATE Users SET passwordHash = ?, failedAttempts = 0, lockedUntil = NULL WHERE userID = ?",
        (generate_password_hash(generated_pw), target_id),
    )
    conn.commit()
    conn.close()
    return f"Password reset for user {target_id} (temporary password: {generated_pw}).", None