from models.db_helper import get_connection

try:
    from src.services.email_service import send_email, EmailServiceError
except ImportError:
    from services.email_service import send_email, EmailServiceError


def create_notification(user_id, title, message, notification_type="General", email_sent=False):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            """INSERT INTO dbo.Notifications (userID, title, message, notificationType, emailSent)
               OUTPUT INSERTED.notificationID
               VALUES (?, ?, ?, ?, ?)""",
            (user_id, title, message, notification_type, 1 if email_sent else 0),
        )
        row = cur.fetchone()
        conn.commit()
        return row[0] if row else None
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def get_user_notifications(user_id, unread_only=False):
    conn = get_connection()
    try:
        cur = conn.cursor()
        query = """SELECT notificationID, title, message, notificationType, isRead, emailSent, createdAt
                   FROM dbo.Notifications
                   WHERE userID = ?"""
        if unread_only:
            query += " AND isRead = 0"
        query += " ORDER BY createdAt DESC"
        cur.execute(query, (user_id,))
        rows = cur.fetchall()
        return [
            {
                "notificationID": r[0],
                "title": r[1],
                "message": r[2],
                "notificationType": r[3],
                "isRead": bool(r[4]),
                "emailSent": bool(r[5]),
                "createdAt": r[6],
            }
            for r in rows
        ]
    finally:
        conn.close()


def mark_notification_read(notification_id, user_id):
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute(
            "UPDATE dbo.Notifications SET isRead = 1 WHERE notificationID = ? AND userID = ?",
            (notification_id, user_id),
        )
        updated = cur.rowcount > 0
        conn.commit()
        return updated
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def notify_and_email(user_id, recipient_email, title, message, notification_type="General"):
    """Attempt email delivery via email_service, then always persist the notification."""
    email_sent = False
    if recipient_email:
        try:
            send_email(recipient_email, title, message)
            email_sent = True
        except EmailServiceError:
            email_sent = False

    notification_id = create_notification(
        user_id=user_id,
        title=title,
        message=message,
        notification_type=notification_type,
        email_sent=email_sent,
    )
    return {"notificationID": notification_id, "emailSent": email_sent}