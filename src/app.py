from flask import Flask
from src.controllers.home_controller import home
from src.controllers.course_controller import course_bp

app = Flask(
    __name__,
    template_folder="views",
    static_folder="static"
)

app.register_blueprint(home)
app.register_blueprint(course_bp)