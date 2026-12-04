class CourseSection:
    def __init__(
        self,
        section_id,
        course_code,
        course_name,
        credits,
        day,
        start_time,
        end_time,
        capacity,
        enrolled_count=0,):

        self.section_id=section_id
        self.course_code=course_code
        self.course_name=course_name
        self.credits=credits
        self.day=day
        self.start_time=start_time  
        self.end_time=end_time      
        self.capacity=capacity
        self.enrolled_count=enrolled_count

    def has_available_seat(self):
        return self.enrolled_count<self.capacity
    def reserve_seat(self):
        if not self.has_available_seat():
            raise ValueError(f"No seats available for section {self.section_id}")
        self.enrolled_count+=1
    def release_seat(self):
        if self.enrolled_count>0:
            self.enrolled_count-=1