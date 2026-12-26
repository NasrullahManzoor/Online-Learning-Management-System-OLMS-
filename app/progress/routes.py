from datetime import datetime
from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from app.extensions import db
from app.models import Course, Enrollment, Lesson, LessonProgress, QuizAttempt
from app.progress import progress_bp


def _is_teacher_or_admin():
    return getattr(current_user, "role", None) in ("teacher", "admin")


@progress_bp.route("/course/<int:course_id>", methods=["GET"])
@login_required
def course_progress(course_id):
    course = Course.query.get_or_404(course_id)
    if not _is_teacher_or_admin():
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard.student_dashboard"))

    enrollments = (
        Enrollment.query.filter(
            Enrollment.course_id == course.id,
            db.func.lower(Enrollment.status).in_(["approved", "active", "enrolled"]),
        )
        .all()
    )

    total_lessons = len(course.lessons)
    lesson_ids = [lesson.id for lesson in course.lessons]
    quiz_ids = [quiz.id for quiz in course.quizzes]

    progress_data = []
    for enrollment in enrollments:
        student = enrollment.student
        if not student:
            continue

        completed_lessons = 0
        if lesson_ids:
            completed_lessons = LessonProgress.query.filter(
                LessonProgress.student_id == student.id,
                LessonProgress.lesson_id.in_(lesson_ids),
                LessonProgress.completed.is_(True),
            ).count()

        percent = round((completed_lessons / total_lessons) * 100) if total_lessons > 0 else 0

        quiz_scores = []
        if quiz_ids:
            attempts = (
                QuizAttempt.query.filter(
                    QuizAttempt.student_id == student.id,
                    QuizAttempt.quiz_id.in_(quiz_ids),
                )
                .order_by(QuizAttempt.attempted_at.desc())
                .all()
            )
            for attempt in attempts:
                quiz_scores.append({
                    "quiz_title": attempt.quiz.title if attempt.quiz else "Quiz",
                    "score": float(attempt.score or 0.0),
                    "total_marks": float(attempt.quiz.total_marks or 0.0) if attempt.quiz else 0.0,
                })

        progress_data.append({
            "student": student,
            "completed_lessons": completed_lessons,
            "progress": percent,
            "quiz_scores": quiz_scores,
        })

    return render_template(
        "progress/course_progress.html",
        course=course,
        progress_data=progress_data,
    )


@progress_bp.route("/my-progress", methods=["GET"])
@login_required
def my_progress():
    enrollments = (
        Enrollment.query.filter(
            Enrollment.student_id == current_user.id,
            db.func.lower(Enrollment.status).in_(["approved", "active", "enrolled"]),
        )
        .all()
    )

    progress_data = []
    for enrollment in enrollments:
        course = enrollment.course
        if not course:
            continue

        total_lessons = len(course.lessons)
        lesson_ids = [lesson.id for lesson in course.lessons]
        quiz_ids = [quiz.id for quiz in course.quizzes]

        completed_lessons = 0
        if lesson_ids:
            completed_lessons = LessonProgress.query.filter(
                LessonProgress.student_id == current_user.id,
                LessonProgress.lesson_id.in_(lesson_ids),
                LessonProgress.completed.is_(True),
            ).count()

        percent = round((completed_lessons / total_lessons) * 100) if total_lessons > 0 else 0

        quiz_scores = []
        if quiz_ids:
            attempts = (
                QuizAttempt.query.filter(
                    QuizAttempt.student_id == current_user.id,
                    QuizAttempt.quiz_id.in_(quiz_ids),
                )
                .order_by(QuizAttempt.attempted_at.desc())
                .all()
            )
            for attempt in attempts:
                quiz_scores.append({
                    "quiz_title": attempt.quiz.title if attempt.quiz else "Quiz",
                    "score": float(attempt.score or 0.0),
                    "total_marks": float(attempt.quiz.total_marks or 0.0) if attempt.quiz else 0.0,
                })

        progress_data.append({
            "course": course,
            "completed_lessons": completed_lessons,
            "total_lessons": total_lessons,
            "progress": percent,
            "quiz_scores": quiz_scores,
        })

    return render_template("progress/my_progress.html", progress_data=progress_data)


@progress_bp.route("/lesson/<int:lesson_id>/toggle", methods=["POST"], endpoint="toggle_lesson")
@progress_bp.route("/lesson/<int:lesson_id>/complete", methods=["POST"], endpoint="toggle_lesson_complete")
@login_required
def toggle_lesson_complete(lesson_id):
    lesson = Lesson.query.get_or_404(lesson_id)
    record = LessonProgress.query.filter_by(
        student_id=current_user.id,
        lesson_id=lesson.id,
    ).first()

    if not record:
        record = LessonProgress(
            student_id=current_user.id,
            lesson_id=lesson.id,
            completed=True,
            completed_at=datetime.utcnow(),
        )
        db.session.add(record)
    else:
        record.completed = not record.completed
        record.completed_at = datetime.utcnow() if record.completed else None

    db.session.commit()
    return redirect(request.referrer or url_for("courses.course_detail", course_id=lesson.course_id))
