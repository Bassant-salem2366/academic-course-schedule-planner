from datetime import timedelta
from flask import Flask
from controllers.auth_controller import auth_bp
from controllers.profile_controller import profile_bp
from controllers.gpa_controller import gpa_bp
from controllers.admin_user_controller import admin_user_bp
app = Flask(__name__)
app.secret_key = "coursecompass-dev-secret"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=30)

app.register_blueprint(auth_bp)
app.register_blueprint(profile_bp)
app.register_blueprint(gpa_bp)
app.register_blueprint(admin_user_bp)


if __name__ == "__main__":
    app.run(debug=True)