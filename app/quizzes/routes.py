from flask import flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from app.extensions import db
from app.models import Course, Question, Quiz, QuizAttempt
from app.quizzes import quizzes_bp


def _parse_positive_float(raw_value, default=1.0):
    try:
        value = float(str(raw_value).strip())
        if value <= 0:
            return None
        return round(value, 2)
    except (TypeError, ValueError):
        return default


def _is_teacher_or_admin():
    return getattr(current_user, "role", None) in ("teacher", "admin")


def _get_existing_attempt(quiz_id):
    return (
        QuizAttempt.query.filter_by(quiz_id=quiz_id, student_id=current_user.id)
        .order_by(QuizAttempt.attempted_at.desc())
        .first()
    )


def _grade_and_save_attempt(quiz):
    score = 0.0
    for question in quiz.questions:
        selected = request.form.get(f"q_{question.id}", "").strip().lower()
        if selected == question.correct_option.lower():
            score += float(question.marks or 0.0)

    total_marks = quiz.recalculate_total_marks()
    attempt = QuizAttempt(
        quiz_id=quiz.id,
        student_id=current_user.id,
        score=round(score, 2),
    )
    db.session.add(attempt)
    db.session.commit()
    return attempt, total_marks


@quizzes_bp.route("/manage/<int:quiz_id>", methods=["GET"])
@login_required
def manage_quiz(quiz_id):
    if not _is_teacher_or_admin():
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard.student_dashboard"))

    quiz = Quiz.query.get_or_404(quiz_id)
    quiz.recalculate_total_marks()
    db.session.commit()
    return render_template("quizzes/manage.html", quiz=quiz, course=quiz.course)


@quizzes_bp.route("/create/<int:course_id>", methods=["GET", "POST"])
@login_required
def create_quiz(course_id):
    if not _is_teacher_or_admin():
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard.student_dashboard"))

    course = Course.query.get_or_404(course_id)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if not title:
            flash("Quiz title is required.", "danger")
            return render_template("quizzes/form.html", course=course, quiz=None)

        quiz = Quiz(course_id=course.id, title=title, total_marks=0.0)
        db.session.add(quiz)
        db.session.flush()

        texts = request.form.getlist("question_text[]")
        opt_a = request.form.getlist("option_a[]")
        opt_b = request.form.getlist("option_b[]")
        opt_c = request.form.getlist("option_c[]")
        opt_d = request.form.getlist("option_d[]")
        corrects = request.form.getlist("correct_option[]")
        marks_list = request.form.getlist("marks[]")

        for i, q_text in enumerate(texts):
            q_text = (q_text or "").strip()
            if not q_text:
                continue

            q_marks = _parse_positive_float(marks_list[i] if i < len(marks_list) else 1.0)
            if q_marks is None:
                db.session.rollback()
                flash("Each question's marks must be greater than 0 (e.g. 0.5, 1, 1.5, 2).", "danger")
                return render_template("quizzes/form.html", course=course, quiz=None)

            correct = ((corrects[i] if i < len(corrects) else "a") or "a").strip().lower()
            if correct not in ("a", "b", "c", "d"):
                correct = "a"

            question = Question(
                quiz_id=quiz.id,
                question_text=q_text,
                option_a=(opt_a[i] if i < len(opt_a) else "").strip(),
                option_b=(opt_b[i] if i < len(opt_b) else "").strip(),
                option_c=(opt_c[i] if i < len(opt_c) else "").strip(),
                option_d=(opt_d[i] if i < len(opt_d) else "").strip(),
                correct_option=correct,
                marks=q_marks,
            )
            db.session.add(question)

        db.session.flush()
        quiz.recalculate_total_marks()
        db.session.commit()

        flash(f"Quiz created! Total Marks: {quiz.total_marks:g}", "success")
        return redirect(url_for("quizzes.manage_quiz", quiz_id=quiz.id))

    return render_template("quizzes/form.html", course=course, quiz=None)


@quizzes_bp.route("/<int:quiz_id>/edit", methods=["GET", "POST"])
@login_required
def edit_quiz(quiz_id):
    if not _is_teacher_or_admin():
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard.student_dashboard"))

    quiz = Quiz.query.get_or_404(quiz_id)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        if not title:
            flash("Quiz title is required.", "danger")
            return render_template("quizzes/form.html", course=quiz.course, quiz=quiz)

        quiz.title = title
        db.session.commit()
        flash("Quiz updated!", "success")
        return redirect(url_for("quizzes.manage_quiz", quiz_id=quiz.id))

    return render_template("quizzes/form.html", course=quiz.course, quiz=quiz)


@quizzes_bp.route("/<int:quiz_id>/delete", methods=["POST"])
@login_required
def delete_quiz(quiz_id):
    if not _is_teacher_or_admin():
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard.student_dashboard"))

    quiz = Quiz.query.get_or_404(quiz_id)
    course_id = quiz.course_id
    db.session.delete(quiz)
    db.session.commit()
    flash("Quiz deleted.", "info")
    return redirect(url_for("courses.course_detail", course_id=course_id))


@quizzes_bp.route("/<int:quiz_id>/questions/add", methods=["GET", "POST"])
@login_required
def add_question(quiz_id):
    if not _is_teacher_or_admin():
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard.student_dashboard"))

    quiz = Quiz.query.get_or_404(quiz_id)

    if request.method == "POST":
        q_text = request.form.get("question_text", "").strip()
        opt_a = request.form.get("option_a", "").strip()
        opt_b = request.form.get("option_b", "").strip()
        opt_c = request.form.get("option_c", "").strip()
        opt_d = request.form.get("option_d", "").strip()
        correct = request.form.get("correct_option", "a").strip().lower()
        marks = _parse_positive_float(request.form.get("marks", "1.0"))

        if not q_text or correct not in ("a", "b", "c", "d") or marks is None:
            flash("Question text, correct option, and valid marks (> 0) are required.", "danger")
            return redirect(url_for("quizzes.add_question", quiz_id=quiz.id))

        question = Question(
            quiz_id=quiz.id,
            question_text=q_text,
            option_a=opt_a,
            option_b=opt_b,
            option_c=opt_c,
            option_d=opt_d,
            correct_option=correct,
            marks=marks,
        )
        db.session.add(question)
        db.session.flush()
        quiz.recalculate_total_marks()
        db.session.commit()

        flash(f"MCQ added ({marks:g} marks). New Total: {quiz.total_marks:g}", "success")
        return redirect(url_for("quizzes.manage_quiz", quiz_id=quiz.id))

    return render_template("quizzes/question_form.html", quiz=quiz, question=None, course=quiz.course)


@quizzes_bp.route("/questions/<int:question_id>/update-marks", methods=["POST"])
@login_required
def update_question_marks(question_id):
    if not _is_teacher_or_admin():
        return jsonify({"error": "Forbidden"}), 403

    question = Question.query.get_or_404(question_id)
    raw_marks = request.form.get("marks")
    if raw_marks is None and request.is_json:
        raw_marks = (request.get_json(silent=True) or {}).get("marks")

    marks = _parse_positive_float(raw_marks)
    if marks is None:
        flash("Marks must be a positive number (e.g. 0.5, 1.25, 2).", "danger")
        return redirect(url_for("quizzes.manage_quiz", quiz_id=question.quiz_id))

    question.marks = marks
    db.session.flush()
    total = question.quiz.recalculate_total_marks()
    db.session.commit()

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"ok": True, "question_id": question.id, "marks": question.marks, "total_marks": total})

    flash(f"MCQ marks updated to {marks:g}. Quiz Total: {total:g}", "success")
    return redirect(url_for("quizzes.manage_quiz", quiz_id=question.quiz_id))


@quizzes_bp.route("/questions/<int:question_id>/delete", methods=["POST"])
@login_required
def delete_question(question_id):
    if not _is_teacher_or_admin():
        flash("Access denied.", "danger")
        return redirect(url_for("dashboard.student_dashboard"))

    question = Question.query.get_or_404(question_id)
    quiz = question.quiz
    db.session.delete(question)
    db.session.flush()
    quiz.recalculate_total_marks()
    db.session.commit()

    flash(f"Question deleted. New Total: {quiz.total_marks:g}", "info")
    return redirect(url_for("quizzes.manage_quiz", quiz_id=quiz.id))


@quizzes_bp.route("/<int:quiz_id>/attempt", methods=["GET", "POST"])
@login_required
def attempt_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)

    if not _is_teacher_or_admin() and _get_existing_attempt(quiz.id):
        flash("You have already attempted this quiz. Each quiz can only be taken once.", "warning")
        return redirect(url_for("quizzes.quiz_result", quiz_id=quiz.id))

    if request.method == "POST":
        attempt, total_marks = _grade_and_save_attempt(quiz)
        flash(f"Quiz submitted! Score: {attempt.score:g} / {total_marks:g}", "success")
        if _is_teacher_or_admin():
            return redirect(url_for("quizzes.manage_quiz", quiz_id=quiz.id))
        return redirect(url_for("quizzes.quiz_result", quiz_id=quiz.id))

    return render_template(
        "quizzes/attempt.html",
        quiz=quiz,
        course=quiz.course,
        questions=quiz.questions,
    )


@quizzes_bp.route("/<int:quiz_id>/submit", methods=["POST"])
@login_required
def submit_quiz(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)

    if not _is_teacher_or_admin() and _get_existing_attempt(quiz.id):
        flash("You have already submitted this quiz.", "warning")
        return redirect(url_for("quizzes.quiz_result", quiz_id=quiz.id))

    attempt, total_marks = _grade_and_save_attempt(quiz)

    flash(f"Quiz submitted! Score: {attempt.score:g} / {total_marks:g}", "success")
    if _is_teacher_or_admin():
        return redirect(url_for("quizzes.manage_quiz", quiz_id=quiz.id))
    return redirect(url_for("quizzes.quiz_result", quiz_id=quiz.id))


@quizzes_bp.route("/<int:quiz_id>/result", methods=["GET"])
@login_required
def quiz_result(quiz_id):
    quiz = Quiz.query.get_or_404(quiz_id)
    total_marks = quiz.recalculate_total_marks()
    attempt = _get_existing_attempt(quiz.id)
    return render_template(
        "quizzes/result.html",
        quiz=quiz,
        course=quiz.course,
        attempt=attempt,
        total_marks=total_marks,
    )
