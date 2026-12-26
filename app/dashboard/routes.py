from flask import render_template, redirect, url_for
from flask_login import current_user, login_required
from app.dashboard import dashboard_bp
from app.decorators import role_required
from app.models import Course, Enrollment, Lesson, LessonProgress, Quiz, QuizAttempt


@dashboard_bp.route("/")
@login_required
def index():
    if current_user.role == "admin":
        return redirect(url_for("dashboard.admin_dashboard"))
    if current_user.role == "teacher":
        return redirect(url_for("dashboard.teacher_dashboard"))
    return redirect(url_for("dashboard.student_dashboard"))


@dashboard_bp.route("/teacher")
@role_required("teacher")
def teacher_dashboard():
    courses = (
        Course.query.filter_by(teacher_id=current_user.id)
        .order_by(Course.created_at.desc())
        .all()
    )
    course_ids = [c.id for c in courses]

    active_enrollments = []
    pending_requests = []
    if course_ids:
        active_enrollments = Enrollment.query.filter(
            Enrollment.course_id.in_(course_ids),
            Enrollment.status == "active",
        ).all()
        pending_requests = (
            Enrollment.query.filter(
                Enrollment.course_id.in_(course_ids),
                Enrollment.status == "pending",
            )
            .order_by(Enrollment.enrolled_at.desc())
            .all()
        )

    # Short unique summary of courses with waiting students
    waiting_titles = []
    for req in pending_requests:
        short_name = req.course.title.split("&")[0].strip() if req.course else "Course"
        if short_name not in waiting_titles:
            waiting_titles.append(short_name)

    if len(waiting_titles) == 0:
        pending_courses_summary = "No pending requests right now."
    elif len(waiting_titles) == 1:
        pending_courses_summary = waiting_titles[0]
    elif len(waiting_titles) == 2:
        pending_courses_summary = f"{waiting_titles[0]} & {waiting_titles[1]}"
    else:
        pending_courses_summary = (
            f"{waiting_titles[0]}, {waiting_titles[1]} +{len(waiting_titles) - 2} more"
        )

    # Build course rows + quiz performance bars
    course_rows = []
    quiz_performance = []
    all_score_pcts = []

    for course in courses:
        student_count = sum(1 for e in active_enrollments if e.course_id == course.id)
        lesson_count = Lesson.query.filter_by(course_id=course.id).count()
        quizzes = Quiz.query.filter_by(course_id=course.id).all()
        quiz_count = len(quizzes)

        quiz_ids = [q.id for q in quizzes]
        course_pcts = []
        if quiz_ids:
            attempts = QuizAttempt.query.filter(QuizAttempt.quiz_id.in_(quiz_ids)).all()
            for att in attempts:
                marks = att.quiz.total_marks if att.quiz and att.quiz.total_marks else 0
                if marks > 0:
                    pct = (att.score / marks) * 100
                    course_pcts.append(pct)
                    all_score_pcts.append(pct)

        title_lower = course.title.lower()
        if "cyber" in title_lower or "security" in title_lower:
            icon_type = "shield"
        elif "network" in title_lower or "web" in title_lower or "flask" in title_lower:
            icon_type = "network"
        elif "lab" in title_lower or "lock" in title_lower or "info" in title_lower:
            icon_type = "lock"
        else:
            icon_type = "book"

        course_rows.append(
            {
                "id": course.id,
                "title": course.title,
                "student_count": student_count,
                "lesson_count": lesson_count,
                "quiz_count": quiz_count,
                "icon_type": icon_type,
            }
        )

        short_label = (
            course.title if len(course.title) <= 24 else course.title[:22].rstrip() + "..."
        )
        quiz_performance.append(
            {
                "title": short_label,
                "full_title": course.title,
                "avg_percent": (
                    round(sum(course_pcts) / len(course_pcts)) if course_pcts else None
                ),
            }
        )

    avg_class_score = (
        round(sum(all_score_pcts) / len(all_score_pcts), 1)
        if all_score_pcts
        else None
    )

    return render_template(
        "dashboard/teacher.html",
        course_rows=course_rows,
        pending_preview=pending_requests[:4],
        pending_requests_count=len(pending_requests),
        pending_courses_summary=pending_courses_summary,
        total_courses=len(courses),
        total_students=len(active_enrollments),
        avg_class_score=avg_class_score,
        quiz_performance=quiz_performance,
    )


@dashboard_bp.route("/admin")
@role_required("admin")
def admin_dashboard():
    return render_template("dashboard/admin.html")


@dashboard_bp.route("/student")
@role_required("student")
def student_dashboard():
    enrollments = (
        Enrollment.query.filter_by(student_id=current_user.id, status="active")
        .order_by(Enrollment.enrolled_at.desc())
        .all()
    )

    course_cards = []
    total_lessons = 0
    total_completed_lessons = 0

    for enrollment in enrollments:
        course = enrollment.course
        lessons = (
            Lesson.query.filter_by(course_id=course.id)
            .order_by(Lesson.order_no.asc(), Lesson.id.asc())
            .all()
        )
        lesson_ids = [l.id for l in lessons]

        completed_ids = set()
        if lesson_ids:
            done_rows = LessonProgress.query.filter(
                LessonProgress.student_id == current_user.id,
                LessonProgress.lesson_id.in_(lesson_ids),
                LessonProgress.completed.is_(True),
            ).all()
            completed_ids = {r.lesson_id for r in done_rows}

        course_total = len(lessons)
        course_done = len(completed_ids)
        percent = round((course_done / course_total) * 100, 1) if course_total > 0 else 0.0
        is_completed = course_total > 0 and course_done == course_total

        next_lesson_id = None
        for lesson in lessons:
            if lesson.id not in completed_ids:
                next_lesson_id = lesson.id
                break

        total_lessons += course_total
        total_completed_lessons += course_done

        title_lower = course.title.lower()
        if "cyber" in title_lower or "security" in title_lower or "hack" in title_lower:
            theme = "cyber"
        elif "flask" in title_lower or "web" in title_lower or "html" in title_lower:
            theme = "web"
        elif "python" in title_lower or "dsa" in title_lower or "data" in title_lower:
            theme = "python"
        else:
            theme = "default"

        course_cards.append(
            {
                "id": course.id,
                "title": course.title,
                "teacher_name": course.teacher.name,
                "total_lessons": course_total,
                "completed_lessons": course_done,
                "progress_percent": percent,
                "is_completed": is_completed,
                "next_lesson_id": next_lesson_id,
                "theme": theme,
            }
        )

    # Smart sort: In-Progress courses pehle, Completed courses baad mein
    course_cards.sort(
        key=lambda c: (1 if c["is_completed"] else 0, -c["progress_percent"], c["title"].lower())
    )

    in_progress_courses = [c for c in course_cards if not c["is_completed"]]
    completed_courses = [c for c in course_cards if c["is_completed"]]
    spotlight_course = in_progress_courses[0] if in_progress_courses else None

    total_remaining_lessons = max(total_lessons - total_completed_lessons, 0)
    overall_progress = (
        round((total_completed_lessons / total_lessons) * 100, 1)
        if total_lessons > 0
        else 0.0
    )

    # Recent Quiz Scores + Average Score
    all_attempts = (
        QuizAttempt.query.filter_by(student_id=current_user.id)
        .order_by(QuizAttempt.attempted_at.desc())
        .all()
    )
    recent_attempts = []
    pct_sum = 0.0
    pct_count = 0

    for attempt in all_attempts:
        quiz = attempt.quiz
        marks = quiz.total_marks if quiz and quiz.total_marks else 0
        score_pct = round((attempt.score / marks) * 100, 1) if marks > 0 else None
        if score_pct is not None:
            pct_sum += score_pct
            pct_count += 1
        if len(recent_attempts) < 5:
            recent_attempts.append(
                {
                    "quiz_title": quiz.title if quiz else "Quiz",
                    "course_title": quiz.course.title if quiz and quiz.course else "",
                    "score": attempt.score,
                    "total_marks": marks,
                    "score_pct": score_pct,
                    "attempted_at": attempt.attempted_at,
                }
            )

    avg_quiz_percent = round(pct_sum / pct_count, 1) if pct_count > 0 else None

    return render_template(
        "dashboard/student.html",
        course_cards=course_cards,
        spotlight_course=spotlight_course,
        total_courses=len(course_cards),
        in_progress_count=len(in_progress_courses),
        completed_count=len(completed_courses),
        total_lessons=total_lessons,
        total_completed_lessons=total_completed_lessons,
        total_remaining_lessons=total_remaining_lessons,
        overall_progress=overall_progress,
        recent_attempts=recent_attempts,
        quiz_attempts_count=len(all_attempts),
        avg_quiz_percent=avg_quiz_percent,
    )
