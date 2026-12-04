class Enrollment:
    def __init__(self,student_id,section_id,credits,status="Confirmed"):
        self.student_id=student_id
        self.section_id=section_id
        self.credits=credits
        self.status=status