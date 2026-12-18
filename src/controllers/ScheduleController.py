from models.ScheduleConflict import ScheduleConflict
from models.RegistrationPolicy import RegistrationPolicy


def _to_minutes(time_value):
    """Convert time into minutes since midnight."""
    if isinstance(time_value, int):
        return time_value

    parts = str(time_value).strip().split(":")
    hours = int(parts[0])
    minutes = int(parts[1]) if len(parts) > 1 else 0

    return hours * 60 + minutes


class ScheduleController:

    def __init__(self, policy=None):
        self.policy = policy

    # FR-07: Add Course to Draft
    def add_course_to_draft(self, draft, section):
        if section is None:
            return {
                "added": False,
                "message": "Section not found",
                "draft": draft,
                "total_credits": draft.total_credits(),
            }

        if not section.has_available_seat():
            return {
                "added": False,
                "full": True,
                "message": f"Section {section.section_id} is full. You can join the waitlist.",
                "draft": draft,
                "total_credits": draft.total_credits(),
            }

        added = draft.add_section(section)
        if not added:
            return {
                "added": False,
                "message": f"Section {section.section_id} is already in your draft",
                "draft": draft,
                "total_credits": draft.total_credits(),
            }

        return {
            "added": True,
            "message": f"Added section {section.section_id} to draft",
            "draft": draft,
            "total_credits": draft.total_credits(),
        }

    def remove_course_from_draft(self, draft, section_id):

        removed = draft.remove_section(section_id)

        return {
            "removed": removed is not None,
            "removed_section": removed,
            "draft": draft,
            "total_credits": draft.total_credits(),
        }

    # FR-09: Time Conflict Detection
    def detect_time_conflicts(self, sections):

        conflicts = []
        count = len(sections)

        for i in range(count):
            for j in range(i + 1, count):

                sec_a = sections[i]
                sec_b = sections[j]

                if sec_a.day != sec_b.day:
                    continue

                start_a = _to_minutes(sec_a.start_time)
                end_a = _to_minutes(sec_a.end_time)

                start_b = _to_minutes(sec_b.start_time)
                end_b = _to_minutes(sec_b.end_time)

                overlap_start = max(start_a, start_b)
                overlap_end = min(end_a, end_b)

                if overlap_start < overlap_end:

                    conflicts.append(
                        ScheduleConflict(
                            section_a=sec_a,
                            section_b=sec_b,
                            day=sec_a.day,
                            overlap_start=overlap_start,
                            overlap_end=overlap_end,
                        )
                    )

        return conflicts

    # FR-09: Alternative Sections
    def suggest_alternative_sections(
        self, selected_section,
        draft_sections, available_sections
    ):
        """
        Return the IDs of non-conflicting alternative sections.
        The caller provides active sections from the current semester.
        """

        remaining = [
            section for section in draft_sections
            if section.section_id != selected_section.section_id
        ]

        existing_ids = {
            section.section_id for section in remaining
        }

        candidates = {}

        for section in available_sections:

            if section.course_code != selected_section.course_code:
                continue

            if section.section_id == selected_section.section_id:
                continue

            if section.section_id in existing_ids:
                continue

            candidates.setdefault(
                section.section_id, []
            ).append(section)

        alternatives = []

        for section_id, slots in candidates.items():

            if not all(
                slot.has_available_seat() for slot in slots
            ):
                continue

            if any(
                self.detect_time_conflicts([slot, existing])
                for slot in slots
                for existing in remaining
            ):
                continue

            alternatives.append(section_id)

        return alternatives

    # FR-12: Credit Hours Validation
    def validate_credit_hours(self, draft, policy=None):

        active_policy = (
            policy if policy is not None else self.policy
        )

        total_credits = draft.total_credits()

        if active_policy is None:
            active_policy = RegistrationPolicy()

        is_valid, message = active_policy.validate_credits(
            total_credits
        )

        return {
            "valid": is_valid,
            "total_credits": total_credits,
            "message": message,
        }