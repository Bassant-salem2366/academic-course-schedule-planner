class FavoriteRepository:

    def list_favorites(self, student_id):

        raise NotImplementedError

    def add_favorite(self, student_id, course_code):

        raise NotImplementedError

    def remove_favorite(self, student_id, course_code):

        raise NotImplementedError