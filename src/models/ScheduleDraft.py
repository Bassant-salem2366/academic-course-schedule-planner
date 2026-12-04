class ScheduleDraft:
    def __init__(self,student_id,sections=None):
        self.student_id=student_id
        self.sections=list(sections) if sections else[]

    def add_section(self,section):
        for existing in self.sections:
            if existing.section_id==section.section_id:
                return False
        self.sections.append(section)
        return True
    def remove_section(self,section_id):
        for i,section in enumerate(self.sections):
            if section.section_id==section_id:
                return self.sections.pop(i)
        return None
    def total_credits(self):
        return sum(section.credits for section in self.sections)
    def clear(self):
        self.sections.clear()

        