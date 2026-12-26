from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from app.courses import courses_bp
from app.decorators import role_required
from app.extensions import db
from app.models import Course, Lesson, Enrollment, Quiz, LessonProgress



@courses_bp.route("/")
@login_required
def list_courses():
    search_query = request.args.get("q", "").strip()

    if search_query:
        courses = (
            Course.query.filter(Course.title.ilike(f"%{search_query}%"))
            .order_by(Course.created_at.desc())
            .all()
        )
    else:
        courses = Course.query.order_by(Course.created_at.desc()).all()

    return render_template("courses/list.html", courses=courses, search_query=search_query)


@courses_bp.route("/<int:course_id>")
@login_required
def course_detail(course_id):
    course = db.get_or_404(Course, course_id)

    is_owner = current_user.role == "teacher" and course.teacher_id == current_user.id
    enrollment = None
    is_enrolled = False

    if current_user.role == "student":
        enrollment = Enrollment.query.filter_by(
            student_id=current_user.id, course_id=course.id
        ).first()
        is_enrolled = enrollment is not None and enrollment.status == "active"

    can_view_lessons = is_owner or is_enrolled or current_user.role == "admin"
    lessons = []
    quizzes = []
    completed_lesson_ids = set()
    progress_percent = 0

    if can_view_lessons:
        lessons = (
            Lesson.query.filter_by(course_id=course.id)
            .order_by(Lesson.order_no.asc(), Lesson.id.asc())
            .all()
        )
        quizzes = Quiz.query.filter_by(course_id=course.id).order_by(Quiz.id.asc()).all()

        if is_enrolled and lessons:
            lesson_ids = [l.id for l in lessons]
            completed_rows = LessonProgress.query.filter(
                LessonProgress.student_id == current_user.id,
                LessonProgress.lesson_id.in_(lesson_ids),
                LessonProgress.completed.is_(True),
            ).all()
            completed_lesson_ids = {r.lesson_id for r in completed_rows}
            progress_percent = round((len(completed_lesson_ids) / len(lessons)) * 100, 1)

    return render_template(
        "courses/detail.html",
        course=course,
        lessons=lessons,
        quizzes=quizzes,
        is_owner=is_owner,
        is_enrolled=is_enrolled,
        enrollment=enrollment,
        can_view_lessons=can_view_lessons,
        completed_lesson_ids=completed_lesson_ids,
        progress_percent=progress_percent,
    )


@courses_bp.route("/create", methods=["GET", "POST"])
@role_required("teacher")
def create_course():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        if not title:
            flash("Course title is required.", "danger")
            return render_template("courses/form.html", action="Create", course=None)

        course = Course(
            title=title,
            description=description,
            teacher_id=current_user.id,
        )
        db.session.add(course)
        db.session.commit()

        flash("Course created successfully!", "success")
        return redirect(url_for("courses.course_detail", course_id=course.id))

    return render_template("courses/form.html", action="Create", course=None)


@courses_bp.route("/<int:course_id>/edit", methods=["GET", "POST"])
@role_required("teacher")
def edit_course(course_id):
    course = db.get_or_404(Course, course_id)

    if course.teacher_id != current_user.id:
        abort(403)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()

        if not title:
            flash("Course title is required.", "danger")
            return render_template("courses/form.html", action="Edit", course=course)

        course.title = title
        course.description = description
        db.session.commit()

        flash("Course updated successfully!", "success")
        return redirect(url_for("courses.course_detail", course_id=course.id))

    return render_template("courses/form.html", action="Edit", course=course)


@courses_bp.route("/<int:course_id>/delete", methods=["POST"])
@role_required("teacher")
def delete_course(course_id):
    course = db.get_or_404(Course, course_id)

    if course.teacher_id != current_user.id:
        abort(403)

    db.session.delete(course)
    db.session.commit()

    flash("Course deleted successfully.", "info")
    return redirect(url_for("courses.list_courses"))
