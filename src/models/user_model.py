from datetime import datetime, timedelta
from werkzeug.security import generate_password_hash, check_password_hash
from models.db_helper import get_connection


def ensure_seed_users():
    conn = get_connection()
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM Users")
    if cur.fetchone()[0] == 0:
        cur.execute(
            """INSERT INTO Users (userID, fullName, universityEmail, passwordHash, role, accountStatus)
               VALUES (?, ?, ?, ?, ?, ?), (?, ?, ?, ?, ?, ?)""",
            (
                202507533, "Bassant Salem", "s-bassant.meselhy@zewailcity.edu.eg",
                generate_password_hash("Student123!"), "Student", "Active",
                1001, "System Admin", "admin@zewailcity.edu.eg",
                generate_password_hash("Admin123!"), "Administrator", "Active",
            ),
        )
        conn.commit()
    conn.close()


def authenticate_user(identifier, password):
    ensure_seed_users()
    conn = get_connection()
    cur = conn.cursor()
    cur.execute(
        """SELECT userID, fullName, universityEmail, passwordHash, role, accountStatus, failedAttempts, lockedUntil
           FROM Users
           WHERE LOWER(universityEmail) = LOWER(?) OR CAST(userID AS VARCHAR) = ?""",
        (identifier, identifier),
    )
    row = cur.fetchone()
    if not row:
        conn.close()
        return None, "Invalid credentials."

    user_id, full_name, email, pw_hash, role, status, attempts, locked_until = row
    now = datetime.now()

    if status == "Deactivated":
        conn.close()
        return None, "Account is deactivated. Please contact the administrator."

    if status == "Pending":
        conn.close()
        return None, "Account is not activated yet. Please activate your account first."

    if locked_until and now < locked_until:
        conn.close()
        return None, "Account temporarily locked for 15 minutes due to failed attempts."

    if check_password_hash(pw_hash, password):
        cur.execute("UPDATE Users SET failedAttempts = 0, lockedUntil = NULL WHERE userID = ?", (user_id,))
        conn.commit()
        conn.close()
        return {"userID": user_id, "fullName": full_name, "role": role}, None

    attempts += 1
    if attempts >= 5:
        lock_time = now + timedelta(minutes=15)
        cur.execute("UPDATE Users SET failedAttempts = ?, lockedUntil = ? WHERE userID = ?", (attempts, lock_time, user_id))
        conn.commit()
        conn.close()
        return None, "Account temporarily locked for 15 minutes due to failed attempts."

    cur.execute("UPDATE Users SET failedAttempts = ? WHERE userID = ?", (attempts, user_id))
    conn.commit()
    conn.close()
    return None, "Invalid credentials."