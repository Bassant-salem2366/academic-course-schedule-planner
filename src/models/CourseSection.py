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
        enrolled_count=0,
    ):
        self.section_id = section_id
        self.course_code = course_code
        self.course_name = course_name
        self.credits = credits
        self.day = day
        self.start_time = start_time
        self.end_time = end_time
        self.capacity = int(capacity) if capacity is not None else 0
        self.enrolled_count = (
            int(enrolled_count) if enrolled_count is not None else 0
        )

    def seats_remaining(self):
        return max(0, self.capacity - self.enrolled_count)

    @property
    def available_seats(self):
        return self.seats_remaining()

    def has_available_seat(self):
        return self.enrolled_count < self.capacity

    def is_full(self):
        return not self.has_available_seat()

    def occupancy_ratio(self):
        if self.capacity <= 0:
            return 1.0
        return self.enrolled_count / self.capacity

    def can_enroll_or_waitlist(self):
        return "enrolled" if self.has_available_seat() else "waitlist"

    def reserve_seat(self):
        if not self.has_available_seat():
            raise ValueError(
                f"No seats available for section {self.section_id}"
            )
        self.enrolled_count += 1

    def release_seat(self):
        if self.enrolled_count > 0:
            self.enrolled_count -= 1