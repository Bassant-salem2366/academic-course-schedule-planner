class SectionChangeNotifier:

    def __init__(self, get_recipients, notify):
        self.get_recipients = get_recipients
        self.notify = notify

    @staticmethod
    def format_value(value):
        if isinstance(value, list):
            return ", ".join(
                f"{day} {start}-{end}"
                for day, start, end in value
            ) or "Not scheduled"

        return str(value) if value is not None else "Not assigned"

    def __call__(self, section_no, changes):
        if not changes:
            return 0

        title = f"Section {section_no} updated"

        lines = [title]

        for field, values in changes.items():
            old = self.format_value(values["old"])
            new = self.format_value(values["new"])
            lines.append(f"{field.title()}: {old} -> {new}")

        message = "\n".join(lines)

        if len(message) > 1000:
            message = message[:997] + "..."

        sent = 0
        failed = 0
        seen = set()

        for recipient in self.get_recipients(section_no):
            user_id = recipient["userID"]

            if user_id in seen:
                continue

            seen.add(user_id)

            try:
                result = self.notify(
                    user_id=user_id,
                    recipient_email=recipient.get("universityEmail"),
                    title=title,
                    message=message,
                    notification_type="SectionChange"
                )

                if result.get("notificationID") is None:
                    raise RuntimeError("Notification was not saved.")

                sent += 1

            except Exception:
                failed += 1

        if failed:
            raise RuntimeError(
                f"{failed} section notifications could not be saved."
            )

        return sent
