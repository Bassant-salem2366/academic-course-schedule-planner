from flask import Flask
from src.controllers.home_controller import home

app = Flask(
    __name__,
    template_folder="views",
    static_folder="static"
)

app.register_blueprint(home)
