from src.models import course
from models import profile_model


class AcademicRepository:

    def get_catalog(self, search=""):

        raise NotImplementedError

    def get_course_details(self, code):

        raise NotImplementedError

    def get_student_profile(self, user_id):

        raise NotImplementedError

    def get_completed_courses(self, student_id):

        raise NotImplementedError


class AcademicDataRepository(AcademicRepository):

    def get_catalog(self, search=""):

        return course.get_catalog(search)

    def get_course_details(self, code):

        return course.get_course_details(code)

    def get_student_profile(self, user_id):

        return profile_model.get_student_profile(user_id)

    def get_completed_courses(self, student_id):

        return profile_model.get_completed_courses(student_id)