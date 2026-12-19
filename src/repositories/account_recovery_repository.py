from contextlib import closing
from src.models.db_helper import get_connection


class SqlAccountRecoveryRepository:

    def find_by_email(self, email):
        with closing(get_connection()) as conn:
            cur = conn.cursor()
            cur.execute(
                """SELECT userID, fullName, universityEmail,
                          accountStatus, passwordHash
                   FROM Users
                   WHERE LOWER(universityEmail) = LOWER(?)""",
                (email,),
            )
            row = cur.fetchone()

            if not row:
                return None

            return {
                "userID": row[0],
                "fullName": row[1],
                "universityEmail": row[2],
                "accountStatus": row[3],
                "passwordHash": row[4],
            }

    def get_password_hash(self, user_id):
        with closing(get_connection()) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT passwordHash FROM Users WHERE userID = ?",
                (user_id,),
            )
            row = cur.fetchone()
            return row[0] if row else None

    def activate(self, user_id):
        with closing(get_connection()) as conn:
            try:
                cur = conn.cursor()
                cur.execute(
                    """UPDATE Users
                       SET accountStatus = 'Active',
                           failedAttempts = 0,
                           lockedUntil = NULL
                       WHERE userID = ?
                         AND accountStatus = 'Pending'""",
                    (user_id,),
                )
                updated = cur.rowcount
                conn.commit()
                return updated
            except Exception:
                conn.rollback()
                raise

    def reset_password(self, user_id, password_hash, expected_old_hash):
        with closing(get_connection()) as conn:
            try:
                cur = conn.cursor()
                cur.execute(
                    """UPDATE Users
                       SET passwordHash = ?,
                           failedAttempts = 0,
                           lockedUntil = NULL
                       WHERE userID = ?
                         AND passwordHash = ?""",
                    (password_hash, user_id, expected_old_hash),
                )
                updated = cur.rowcount
                conn.commit()
                return updated
            except Exception:
                conn.rollback()
                raise
