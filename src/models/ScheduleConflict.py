class ScheduleConflict:
    def __init__(self,section_a,section_b,day,overlap_start,overlap_end):
        self.section_a=section_a
        self.section_b=section_b
        self.day=day
        self.overlap_start=overlap_start
        self.overlap_end=overlap_end

    def __str__(self):
        return (
            f"Conflict on {self.day} between {self.section_a.course_code}"
            f"({self.section_a.section_id}) and {self.section_b.course_code}"
            f"({self.section_b.section_id}) [{self.overlap_start} - {self.overlap_end}]"
        )

    