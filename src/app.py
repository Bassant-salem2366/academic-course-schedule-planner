import os
import sys
import secrets

from datetime import timedelta
from flask import Flask
from jinja2 import ChoiceLoader, FileSystemLoader


SRC_DIR = os.path.dirname(os.path.abspath(__file__))
BASE_DIR = os.path.dirname(SRC_DIR)

if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)


from src.controllers.home_controller import home
from src.controllers.course_controller import course_bp
from src.controllers.admin_course_controller import admin_course_bp
from controllers.auth_controller import auth_bp
from controllers.profile_controller import profile_bp
from controllers.gpa_controller import gpa_bp
from controllers.admin_user_controller import admin_user_bp
from controllers.timetable_controller import timetable_bp
from src.controllers.progress_controller import progress_bp
from src.controllers.waitlist_controller import waitlist_bp
from src.controllers.semester_controller import semester_bp
from src.controllers.export_controller import export_bp
from src.controllers.favorites_controller import favorites_bp
from src.controllers.comparison_controller import comparison_bp



def create_app(config_name=None):

    if config_name is None:
        config_name = os.getenv(
            "APP_CONFIG", "development"
        )

    if config_name not in (
        "development",
        "testing",
        "production"
    ):
        raise ValueError("Invalid configuration")

 
    app = Flask(
        __name__,
        template_folder="views",
        static_folder="static"
    )

   
    app.config.update(
        DEBUG=(config_name == "development"),
        TESTING=(config_name == "testing"),
        PERMANENT_SESSION_LIFETIME=timedelta(minutes=30)
    )

    secret_key = os.getenv("SECRET_KEY")

    if config_name == "production" and not secret_key:
        raise RuntimeError(
            "SECRET_KEY is required in production"
        )

    app.secret_key = secret_key or secrets.token_hex(32)

    app.jinja_loader = ChoiceLoader([
        app.jinja_loader,
        FileSystemLoader(
            os.path.join(SRC_DIR, "templates")
        )
    ])

   
    app.register_blueprint(auth_bp)
    app.register_blueprint(home, url_prefix="/home")
    app.register_blueprint(course_bp)
    app.register_blueprint(admin_course_bp)
    app.register_blueprint(profile_bp)
    app.register_blueprint(gpa_bp)
    app.register_blueprint(admin_user_bp)
    app.register_blueprint(timetable_bp)
    app.register_blueprint(progress_bp)
    app.register_blueprint(waitlist_bp)
    app.register_blueprint(semester_bp)
    app.register_blueprint(export_bp)
    app.register_blueprint(favorites_bp)
    app.register_blueprint(comparison_bp)

    return app



app = create_app()


if __name__ == "__main__":

    app.run()