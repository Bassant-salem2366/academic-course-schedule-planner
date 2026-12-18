class ScheduleDraft:
    def __init__(self, student_id, sections=None):
        self.student_id = student_id
        self.sections = list(sections) if sections else []

    def has_section(self, section_id):
        for existing in self.sections:
            if existing.section_id == section_id:
                return True
        return False

    def section_ids(self):
        return [section.section_id for section in self.sections]

    def count(self):
        return len(self.sections)

    def add_section(self, section):
        if section is None:
            return False
        if self.has_section(section.section_id):
            return False
        self.sections.append(section)
        return True

    def add_sections(self, sections):
        added = []
        skipped = []
        for section in sections:
            if self.add_section(section):
                added.append(section.section_id)
            else:
                skipped.append(getattr(section, "section_id", None))
        return {"added": added, "skipped": skipped}

    def remove_section(self, section_id):
        for i, section in enumerate(self.sections):
            if section.section_id == section_id:
                return self.sections.pop(i)
        return None

    def total_credits(self):
        return sum(getattr(section, "credits", 0) for section in self.sections)

    def clear(self):
        self.sections.clear()

    def add_section_to_db(self, cursor, section_id, table_name="ScheduleDraft"):
        cursor.execute(
            f"""
            IF NOT EXISTS (
                SELECT 1 FROM {table_name}
                WHERE student_id = ? AND section_id = ?
            )
            INSERT INTO {table_name} (student_id, section_id)
            VALUES (?, ?)
            """,
            (self.student_id, section_id, self.student_id, section_id),
        )

    def remove_section_from_db(self, cursor, section_id, table_name="ScheduleDraft"):
        cursor.execute(
            f"DELETE FROM {table_name} WHERE student_id = ? AND section_id = ?",
            (self.student_id, section_id),
        )

    def clear_db(self, cursor, table_name="ScheduleDraft"):
        cursor.execute(
            f"DELETE FROM {table_name} WHERE student_id = ?",
            (self.student_id,),
        )