from models.db_helper import get_connection
from models import user_model, notification_model
from src.repositories.favorite_repository import FavoriteRepository


class AccountRepository:
    def authenticate(self, identifier, password):
        raise NotImplementedError

    def get_by_identifier(self, identifier):
        raise NotImplementedError


class SqlAccountRepository(AccountRepository):
    def authenticate(self, identifier, password):
        return user_model.authenticate_user(identifier, password)

    def get_by_identifier(self, identifier):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """SELECT userID, fullName, universityEmail, role, accountStatus
               FROM Users
               WHERE LOWER(universityEmail) = LOWER(?) OR CAST(userID AS VARCHAR) = ?""",
            (identifier, identifier),
        )
        row = cur.fetchone()
        conn.close()
        if not row:
            return None
        return {
            "userID": row[0],
            "fullName": row[1],
            "universityEmail": row[2],
            "role": row[3],
            "accountStatus": row[4],
        }


class NotificationRepository:
    def add(self, user_id, title, message, notification_type="General", email_sent=False):
        raise NotImplementedError

    def list_for_user(self, user_id, unread_only=False):
        raise NotImplementedError

    def mark_read(self, notification_id, user_id):
        raise NotImplementedError


class SqlNotificationRepository(NotificationRepository):
    def add(self, user_id, title, message, notification_type="General", email_sent=False):
        return notification_model.create_notification(
            user_id, title, message, notification_type, email_sent
        )

    def list_for_user(self, user_id, unread_only=False):
        return notification_model.get_user_notifications(user_id, unread_only)

    def mark_read(self, notification_id, user_id):
        return notification_model.mark_notification_read(notification_id, user_id)


class SqlFavoriteRepository(FavoriteRepository):
    """Concrete SQL Server persistence for student favorite courses."""

    def list_favorites(self, student_id):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """SELECT f.courseCode,
                      COALESCE(c.title, f.courseCode) AS title,
                      COALESCE(c.creditHours, 0) AS creditHours
               FROM dbo.FavoriteCourses f
               LEFT JOIN dbo.Course c ON UPPER(c.code) = UPPER(f.courseCode)
               WHERE f.studentNO = ?
               ORDER BY f.courseCode""",
            (student_id,),
        )
        rows = cur.fetchall()
        conn.close()
        return [
            {
                "code": r[0],
                "title": r[1],
                "creditHours": r[2],
            }
            for r in rows
        ]

    def add_favorite(self, student_id, course_code):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "SELECT 1 FROM dbo.FavoriteCourses WHERE studentNO = ? AND courseCode = ?",
            (student_id, course_code),
        )
        if cur.fetchone():
            conn.close()
            return False, "Course is already in favorites."

        cur.execute(
            "INSERT INTO dbo.FavoriteCourses (studentNO, courseCode) VALUES (?, ?)",
            (student_id, course_code),
        )
        conn.commit()
        conn.close()
        return True, f"{course_code} added to favorites."

    def remove_favorite(self, student_id, course_code):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "DELETE FROM dbo.FavoriteCourses WHERE studentNO = ? AND courseCode = ?",
            (student_id, course_code),
        )
        deleted = cur.rowcount > 0
        conn.commit()
        conn.close()
        if deleted:
            return True, f"{course_code} removed from favorites."
        return False, "Course is not in favorites."
    
    def add_favorite(self, student_id, course_code):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            """IF NOT EXISTS (
                   SELECT 1 FROM dbo.FavoriteCourses WHERE studentNO = ? AND courseCode = ?
               )
               INSERT INTO dbo.FavoriteCourses (studentNO, courseCode) VALUES (?, ?)""",
            (student_id, course_code, student_id, course_code),
        )
        conn.commit()
        conn.close()
        return True

    def remove_favorite(self, student_id, course_code):
        conn = get_connection()
        cur = conn.cursor()
        cur.execute(
            "DELETE FROM dbo.FavoriteCourses WHERE studentNO = ? AND courseCode = ?",
            (student_id, course_code),
        )
        deleted = cur.rowcount > 0
        conn.commit()
        conn.close()
        return deleted
    