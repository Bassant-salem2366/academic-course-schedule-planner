from flask import Blueprint, render_template
from flask import request, redirect, url_for, session

from models.user_model import authenticate_user


auth_bp = Blueprint("auth", __name__)


# Login

@auth_bp.route("/", methods=["GET"])
@auth_bp.route("/login", methods=["GET", "POST"])
def login():

    error = None

    if request.method == "POST":

        identifier = request.form.get(
            "identifier", ""
        ).strip()

        password = request.form.get("password", "")

        user, error = authenticate_user(
            identifier,
            password
        )

        if user:

            session.permanent = True
            session["userID"] = user["userID"]
            session["fullName"] = user["fullName"]
            session["role"] = user["role"]

            if user["role"] == "Administrator":

                return redirect(
                    url_for("auth.admin_dashboard")
                )

            return redirect(
                url_for("auth.student_dashboard")
            )

    return render_template("login.html", error=error)


# Student Dashboard

@auth_bp.route("/student/dashboard")
def student_dashboard():

    if session.get("role") != "Student":

        return redirect(url_for("auth.login"))

    if session.get("userID") is None:

        return redirect(url_for("auth.login"))

    cards = [
        {
            "title": "Profile & Academic Record",
            "description": "View your academic information.",
            "endpoint": "profile.profile"
        },
        {
            "title": "Course Catalog",
            "description": "Explore courses and prerequisites.",
            "endpoint": "course.catalog"
        },
        {
            "title": "Timetable & Registration",
            "description": "Plan, register and export your schedule.",
            "endpoint": "timetable.index"
        },
        {
            "title": "Degree Progress",
            "description": "Track completed credits and requirements.",
            "endpoint": "progress.degree_progress"
        },
        {
            "title": "GPA Calculator",
            "description": "Calculate your academic GPA.",
            "endpoint": "gpa.gpa"
        },
        {
            "title": "Waitlist",
            "description": "View and manage waitlist requests.",
            "endpoint": "waitlist.waitlist"
        },
        {
            "title": "Favorite Courses",
            "description": "Save courses you are interested in.",
            "endpoint": "favorites.favorite_courses"
        },
        {
            "title": "FAQ",
            "description": "Find answers to common questions.",
            "endpoint": "auth.faq"
        }
    ]

    return render_template(
        "dashboard.html",
        page_title="Student Dashboard",
        full_name=session.get("fullName") or "Student",
        cards=cards
    )


# Admin Dashboard

@auth_bp.route("/admin/dashboard")
def admin_dashboard():

    if session.get("role") != "Administrator":

        return redirect(url_for("auth.login"))

    if session.get("userID") is None:

        return redirect(url_for("auth.login"))

    cards = [
        {
            "title": "Manage Users",
            "description": "Manage system accounts.",
            "endpoint": "admin_user.manage_users"
        },
        {
            "title": "Manage Courses & Sections",
            "description": "Add, edit and archive courses and sections.",
            "endpoint": "admin_course.manage_courses"
        },
        {
            "title": "Semester Settings",
            "description": "Manage semester dates and credit limits.",
            "endpoint": "semester.semester_settings"
        },
        {
            "title": "Course Catalog",
            "description": "View available courses.",
            "endpoint": "course.catalog"
        },
        {
            "title": "FAQ",
            "description": "Find answers to common questions.",
            "endpoint": "auth.faq"
        }
    ]

    return render_template(
        "dashboard.html",
        page_title="Admin Dashboard",
        full_name=session.get("fullName") or "Administrator",
        cards=cards
    )


# FAQ

@auth_bp.route("/faq")
def faq():

    return render_template("faq.html")


# Logout

@auth_bp.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("auth.login"))