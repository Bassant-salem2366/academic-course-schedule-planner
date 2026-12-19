import re
import secrets

from datetime import datetime

from flask import Blueprint, render_template
from flask import request, abort, redirect
from flask import url_for, current_app, session

from src.repositories.admin_course_repository import AdminCourseRepository

default_repository = AdminCourseRepository()


def get_admin_repository():
    repository = current_app.config.get("ADMIN_COURSE_REPOSITORY")
    if repository is None:
        return default_repository
    return repository

from src.services.section_changes import get_section_changes

from src.services.section_change_notifications import SectionChangeNotifier


def get_section_change_provider():
    provider = current_app.config.get("SECTION_CHANGE_PROVIDER")

    if provider is not None:
        return provider

    recipients = current_app.config.get(
        "SECTION_CHANGE_RECIPIENTS_PROVIDER"
    )

    if recipients is None:
        return None

    notify = current_app.config.get(
        "SECTION_CHANGE_NOTIFICATION_PROVIDER"
    )

    if notify is None:
        from src.models.notification_model import notify_and_email
        notify = notify_and_email

    return SectionChangeNotifier(recipients, notify)



admin_course_bp = Blueprint(
    'admin_course',
    __name__,
    url_prefix='/admin'
)


DAYS = (
    'Sunday',
    'Monday',
    'Tuesday',
    'Wednesday',
    'Thursday',
    'Friday',
    'Saturday'
)


# Admin Authorization

@admin_course_bp.before_request
def check_admin():

    if session.get('role') != 'Administrator':
        abort(403)

    if request.method == 'POST':

        token = request.form.get('csrf_token', '')
        saved_token = session.get('admin_csrf', '')

        if not saved_token or not secrets.compare_digest(
            token.encode('utf-8'),
            saved_token.encode('utf-8')
        ):
            abort(403)

    elif 'admin_csrf' not in session:

        session['admin_csrf'] = secrets.token_urlsafe(32)


# Validate numeric values

def number(value, label, minimum=1):

    try:

        n = int(value)

    except (ValueError, TypeError):

        raise AdminCourseRepository.ValidationError(
            f'{label} must be a whole number.'
        )

    if not minimum <= n <= 2147483647:

        raise AdminCourseRepository.ValidationError(
            f'{label} must be between '
            f'{minimum} and 2147483647.'
        )

    return n


# Validate course data

def course_data(existing=None):

    code = (
        existing.code if existing
        else request.form.get(
            'code', ''
        ).strip().upper()
    )

    title = request.form.get(
        'title', ''
    ).strip()

    department = request.form.get(
        'department', ''
    ).strip()

    description = request.form.get(
        'description', ''
    ).strip()

    credits = number(
        request.form.get('credits'),
        'Credit hours'
    )

    if not existing and not re.fullmatch(
        r'[A-Z0-9][A-Z0-9-]{0,99}', code
    ):

        raise AdminCourseRepository.ValidationError(
            'Course code must contain letters, '
            'numbers or hyphens, without spaces.'
        )

    if (
        not title
        or not department
        or len(title) > 100
        or len(department) > 100
        or len(description) > 500
    ):

        raise AdminCourseRepository.ValidationError(
            'Enter a title and department '
            '(up to 100 characters); '
            'description up to 500.'
        )

    return code, title, department, credits, description


# Validate time slots

def parse_slots(value):

    slots = []

    for line in value.splitlines():

        if not line.strip():
            continue

        parts = [
            p.strip()
            for p in line.split(',')
        ]

        if (
            len(parts) != 3
            or parts[0].title() not in DAYS
        ):

            raise AdminCourseRepository.ValidationError(
                'Use one slot per line: '
                'Tuesday,09:00,11:00.'
            )

        day = parts[0].title()

        if not all(
            re.fullmatch(r'\d{2}:\d{2}', p)
            for p in parts[1:]
        ):

            raise AdminCourseRepository.ValidationError(
                'Use 24-hour time in HH:MM format.'
            )

        try:

            start, end = (
                datetime.strptime(
                    p, '%H:%M'
                ).strftime('%H:%M')

                for p in parts[1:]
            )

        except ValueError:

            raise AdminCourseRepository.ValidationError(
                'Enter valid start and end times.'
            )

        if start >= end:

            raise AdminCourseRepository.ValidationError(
                'End time must be later than start time.'
            )

        if any(
            d == day and a < end and b > start
            for d, a, b in slots
        ):

            raise AdminCourseRepository.ValidationError(
                'Time slots within the same section overlap.'
            )

        slots.append((day, start, end))

    if not slots:

        raise AdminCourseRepository.ValidationError(
            'Enter at least one time slot.'
        )

    if len(slots) > 50:

        raise AdminCourseRepository.ValidationError(
            'Maximum 50 time slots per section.'
        )

    return slots


# Validate section data

def section_data(existing=None):

    section_no = (
        existing.sectionNo if existing
        else number(
            request.form.get('section_no'),
            'Section number'
        )
    )

    course_code = request.form.get(
        'course_code', ''
    ).strip()

    semester_id = number(
        request.form.get('semester_id'),
        'Semester ID',
        minimum=0
    )

    instructor = request.form.get(
        'instructor', ''
    ).strip()

    room = request.form.get(
        'room', ''
    ).strip()

    capacity = number(
        request.form.get('capacity'),
        'Capacity',
        minimum=0
    )

    if (
        not course_code
        or not instructor
        or not room
        or len(instructor) > 100
        or len(room) > 50
    ):

        raise AdminCourseRepository.ValidationError(
            'Choose a course and enter an instructor '
            'and room (max. 100 and 50 characters).'
        )

    slots = parse_slots(
        request.form.get('slots', '')
    )

    return (
        section_no,
        course_code,
        semester_id,
        instructor,
        room,
        capacity,
        slots
    )


# Handle database errors

def database_error(exc):

    current_app.logger.exception(
        'Admin database operation failed'
    )

    return (
        'Database operation failed. '
        'No changes were saved. '
        'Check the server log.'
    )


# Admin Dashboard

@admin_course_bp.route('/courses')
def manage_courses():

    sections, slots = get_admin_repository().get_all_sections()

    return render_template(
        'admin_courses.html',
        courses=get_admin_repository().get_all_courses(),
        sections=sections,
        slots=slots,
        csrf_token=session['admin_csrf'],
        message=request.args.get('message', '')
    )


# Add and Edit Course

@admin_course_bp.route(
    '/courses/add',
    methods=['GET', 'POST']
)

@admin_course_bp.route(
    '/courses/<code>/edit',
    methods=['GET', 'POST']
)
def course_form(code=None):

    course = (
        get_admin_repository().get_course_by_code(code)
        if code is not None
        else None
    )

    if code is not None and course is None:

        abort(404)

    error = None

    if request.method == 'POST':

        try:

            data = course_data(course)

            if course:

                get_admin_repository().update_course(*data)

            else:

                get_admin_repository().add_course(*data)

            return redirect(
                url_for(
                    'admin_course.manage_courses',
                    message='Course saved successfully.'
                ),
                code=303
            )

        except AdminCourseRepository.ValidationError as exc:

            error = str(exc)

        except Exception as exc:

            error = database_error(exc)

    return render_template(
        'admin_course_form.html',
        course=course,
        error=error,
        csrf_token=session['admin_csrf']
    )


# Archive Course

@admin_course_bp.route(
    '/courses/<code>/archive',
    methods=['GET', 'POST']
)
def archive_course_action(code):

    course = get_admin_repository().get_course_by_code(code)

    if not course:

        abort(404)

    error = None

    if request.method == 'POST':

        try:

            get_admin_repository().archive_course(code)

            return redirect(
                url_for(
                    'admin_course.manage_courses',
                    message='Course archived.'
                ),
                code=303
            )

        except AdminCourseRepository.ValidationError as exc:

            error = str(exc)

        except Exception as exc:

            error = database_error(exc)

    return render_template(
        'admin_archive.html',
        name=course.code + ' — ' + course.title,
        kind='course',
        error=error,
        csrf_token=session['admin_csrf']
    )


# Add and Edit Section

@admin_course_bp.route(
    '/sections/add',
    methods=['GET', 'POST']
)

@admin_course_bp.route(
    '/sections/<int:section_no>/edit',
    methods=['GET', 'POST']
)
def section_form(section_no=None):

    section, slots = (
        get_admin_repository().get_section(section_no)
        if section_no is not None
        else (None, [])
    )

    if section_no is not None and section is None:

        abort(404)

    if (
        section is not None
        and section.SectionStatus != 'Active'
    ):

        abort(
            409,
            'Archived sections cannot be edited.'
        )

    error = None

    if request.method == 'POST':

        try:

            data = section_data(section)

            changes = {}

            if section is not None:

                changes = get_section_changes(
                    section,
                    slots,
                    data[3],
                    data[4],
                    data[6]
                )

            get_admin_repository().save_section(
                *data,
                editing=section is not None
            )

            message = 'Section saved successfully.'

            if changes:

                provider = get_section_change_provider()

                if provider is None:

                    message = (
                        'Section saved. '
                        'Notification service unavailable.'
                    )

                else:

                    try:

                        provider(section_no, changes)

                    except Exception:

                        current_app.logger.exception(
                            'Section notification failed.'
                        )

                        message = (
                            'Section saved. '
                            'Notification failed.'
                        )

            return redirect(
                url_for(
                    'admin_course.manage_courses',
                    message=message
                ),
                code=303
            )

        except AdminCourseRepository.ValidationError as exc:

            error = str(exc)

        except Exception as exc:

            error = database_error(exc)

    slot_text = '\n'.join(
        f'{s.dayOfWeek},'
        f'{s.startTime:%H:%M},'
        f'{s.endTime:%H:%M}'

        for s in slots
    )

    courses = [
        c for c in get_admin_repository().get_all_courses()

        if c.CourseStatus == 'Active'
        or (section and c.code == section.courseCode)
    ]

    return render_template(
        'admin_section_form.html',
        section=section,
        slot_text=slot_text,
        courses=courses,
        semesters=get_admin_repository().get_semesters(),
        error=error,
        csrf_token=session['admin_csrf']
    )


# Archive Section

@admin_course_bp.route(
    '/sections/<int:section_no>/archive',
    methods=['GET', 'POST']
)
def archive_section_action(section_no):

    section, _ = get_admin_repository().get_section(section_no)

    if not section:

        abort(404)

    error = None

    if request.method == 'POST':

        try:

            get_admin_repository().archive_section(section_no)

            return redirect(
                url_for(
                    'admin_course.manage_courses',
                    message='Section archived.'
                ),
                code=303
            )

        except AdminCourseRepository.ValidationError as exc:

            error = str(exc)

        except Exception as exc:

            error = database_error(exc)

    return render_template(
        'admin_archive.html',
        name=(
            f'Section {section.sectionNo}'
            f' — {section.courseCode}'
        ),
        kind='section',
        error=error,
        csrf_token=session['admin_csrf']
    )