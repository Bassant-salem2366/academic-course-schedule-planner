from src.models import admin_course


class AdminCourseRepository:

    ValidationError = admin_course.ValidationError

    def get_all_courses(self):
        return admin_course.get_all_courses()

    def get_all_sections(self):
        return admin_course.get_all_sections()

    def get_course_by_code(self, code):
        return admin_course.get_course_by_code(code)

    def add_course(self, *args, **kwargs):
        return admin_course.add_course(*args, **kwargs)

    def update_course(self, *args, **kwargs):
        return admin_course.update_course(*args, **kwargs)

    def archive_course(self, code):
        return admin_course.archive_course(code)

    def get_semesters(self):
        return admin_course.get_semesters()

    def get_section(self, section_no):
        return admin_course.get_section(section_no)

    def save_section(self, *args, **kwargs):
        return admin_course.save_section(*args, **kwargs)

    def archive_section(self, section_no):
        return admin_course.archive_section(section_no)
