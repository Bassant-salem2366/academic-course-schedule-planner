from flask import Blueprint, render_template, request, redirect, url_for, session
from models.user_model import authenticate_user

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/", methods=["GET"])
@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")
        user, error = authenticate_user(identifier, password)
        if user:
            session.permanent = True
            session["userID"] = user["userID"]
            session["fullName"] = user["fullName"]
            session["role"] = user["role"]
            if user["role"] == "Administrator":
                return redirect(url_for("auth.admin_dashboard"))
            return redirect(url_for("auth.student_dashboard"))
    return render_template("login.html", error=error)


@auth_bp.route("/student/dashboard")
def student_dashboard():
    if session.get("role") != "Student":
        return redirect(url_for("auth.login"))
    return f"Welcome Student: {session.get('fullName')} | <a href='/student/profile'>Profile & Record</a> | <a href='/student/gpa'>GPA Calculator</a> | <a href='/courses'>Course Catalog</a> | <a href='/student/timetable'>Timetable & Registration</a> | <a href='/logout'>Logout</a>"

@auth_bp.route("/admin/dashboard")
def admin_dashboard():
    if session.get("role") != "Administrator":
        return redirect(url_for("auth.login"))
    return f"Welcome Admin: {session.get('fullName')} | <a href='/admin/users'>Manage Users</a> | <a href='/admin/courses'>Manage Courses & Sections</a> | <a href='/logout'>Logout</a>"


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))