import os
import uuid
from flask import (
    render_template,
    redirect,
    url_for,
    flash,
    request,
    abort,
    current_app,
    send_from_directory,
)
from flask_login import login_required, current_user
from werkzeug.utils import secure_filename
from app.lessons import lessons_bp
from app.decorators import role_required
from app.extensions import db
from app.models import Course, Lesson, Enrollment, Material, LessonProgress


def allowed_file(filename):
    """Check karta hai ke file ki extension allowed list mein hai ya nahi."""
    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower() in current_app.config["ALLOWED_EXTENSIONS"]
    )


# 1. Naya lesson banana (sirf course ke Teacher ke liye)
@lessons_bp.route("/course/<int:course_id>/create", methods=["GET", "POST"])
@role_required("teacher")
def create_lesson(course_id):
    course = db.get_or_404(Course, course_id)

    if course.teacher_id != current_user.id:
        abort(403)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()

        if not title:
            flash("Lesson title is required.", "danger")
            return render_template("lessons/form.html", action="Add", course=course, lesson=None)

        last_lesson = (
            Lesson.query.filter_by(course_id=course.id)
            .order_by(Lesson.order_no.desc())
            .first()
        )
        next_order = (last_lesson.order_no + 1) if last_lesson else 1

        lesson = Lesson(
            course_id=course.id,
            title=title,
            content=content,
            order_no=next_order,
        )
        db.session.add(lesson)
        db.session.commit()

        flash("Lesson added successfully!", "success")
        return redirect(url_for("courses.course_detail", course_id=course.id))

    return render_template("lessons/form.html", action="Add", course=course, lesson=None)


# 2. Lesson aur uske materials dekhna (enrolled student, course ka teacher, ya admin)
@lessons_bp.route("/<int:lesson_id>")
@login_required
def view_lesson(lesson_id):
    lesson = db.get_or_404(Lesson, lesson_id)
    course = lesson.course
    is_completed = False

    if current_user.role == "student":
        enrolled = Enrollment.query.filter_by(
            student_id=current_user.id, course_id=course.id
        ).first()
        if not enrolled:
            abort(403)
        progress = LessonProgress.query.filter_by(
            student_id=current_user.id, lesson_id=lesson.id, completed=True
        ).first()
        is_completed = progress is not None
    elif current_user.role == "teacher" and course.teacher_id != current_user.id:
        abort(403)

    materials = Material.query.filter_by(lesson_id=lesson.id).all()
    is_owner = current_user.role == "teacher" and course.teacher_id == current_user.id

    return render_template(
        "lessons/detail.html",
        lesson=lesson,
        course=course,
        materials=materials,
        is_owner=is_owner,
        is_completed=is_completed,
    )


# 3. Lesson edit karna (sirf course ke Teacher ke liye)
@lessons_bp.route("/<int:lesson_id>/edit", methods=["GET", "POST"])
@role_required("teacher")
def edit_lesson(lesson_id):
    lesson = db.get_or_404(Lesson, lesson_id)
    course = lesson.course

    if course.teacher_id != current_user.id:
        abort(403)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        content = request.form.get("content", "").strip()

        if not title:
            flash("Lesson title is required.", "danger")
            return render_template("lessons/form.html", action="Edit", course=course, lesson=lesson)

        lesson.title = title
        lesson.content = content
        db.session.commit()

        flash("Lesson updated successfully!", "success")
        return redirect(url_for("courses.course_detail", course_id=course.id))

    return render_template("lessons/form.html", action="Edit", course=course, lesson=lesson)


# 4. Lesson delete karna (sirf course ke Teacher ke liye)
@lessons_bp.route("/<int:lesson_id>/delete", methods=["POST"])
@role_required("teacher")
def delete_lesson(lesson_id):
    lesson = db.get_or_404(Lesson, lesson_id)
    course = lesson.course

    if course.teacher_id != current_user.id:
        abort(403)

    for mat in lesson.materials:
        if mat.file_type != "video_link":
            full_path = os.path.join(current_app.config["UPLOAD_FOLDER"], mat.file_path)
            if os.path.exists(full_path):
                os.remove(full_path)

    db.session.delete(lesson)
    db.session.commit()

    flash("Lesson deleted successfully.", "info")
    return redirect(url_for("courses.course_detail", course_id=course.id))


# 5. Lesson ko upar ya neeche reorder karna (sirf course ke Teacher ke liye)
@lessons_bp.route("/<int:lesson_id>/move/<direction>", methods=["POST"])
@role_required("teacher")
def move_lesson(lesson_id, direction):
    lesson = db.get_or_404(Lesson, lesson_id)
    course = lesson.course

    if course.teacher_id != current_user.id:
        abort(403)

    if direction not in ("up", "down"):
        abort(400)

    lessons = (
        Lesson.query.filter_by(course_id=course.id)
        .order_by(Lesson.order_no.asc(), Lesson.id.asc())
        .all()
    )

    idx = next((i for i, item in enumerate(lessons) if item.id == lesson.id), None)
    if idx is None:
        return redirect(url_for("courses.course_detail", course_id=course.id))

    if direction == "up" and idx > 0:
        other = lessons[idx - 1]
        lesson.order_no, other.order_no = other.order_no, lesson.order_no
        db.session.commit()
    elif direction == "down" and idx < len(lessons) - 1:
        other = lessons[idx + 1]
        lesson.order_no, other.order_no = other.order_no, lesson.order_no
        db.session.commit()

    return redirect(url_for("courses.course_detail", course_id=course.id))


# 6. Material add karna: File Upload ya Video Link (sirf course ke Teacher ke liye)
@lessons_bp.route("/<int:lesson_id>/materials/add", methods=["POST"])
@role_required("teacher")
def add_material(lesson_id):
    lesson = db.get_or_404(Lesson, lesson_id)
    course = lesson.course

    if course.teacher_id != current_user.id:
        abort(403)

    title = request.form.get("title", "").strip()
    video_link = request.form.get("video_link", "").strip()
    uploaded_file = request.files.get("file")

    if not title:
        flash("Material title is required.", "danger")
        return redirect(url_for("lessons.view_lesson", lesson_id=lesson.id))

    has_file = uploaded_file and uploaded_file.filename != ""

    if not has_file and not video_link:
        flash("Please upload a file or provide a video link.", "danger")
        return redirect(url_for("lessons.view_lesson", lesson_id=lesson.id))

    if has_file:
        if not allowed_file(uploaded_file.filename):
            flash(
                "Invalid file type! Allowed: pdf, doc, docx, ppt, pptx, png, jpg, txt.",
                "danger",
            )
            return redirect(url_for("lessons.view_lesson", lesson_id=lesson.id))

        safe_name = secure_filename(uploaded_file.filename)
        unique_name = f"{uuid.uuid4().hex[:8]}_{safe_name}"
        ext = safe_name.rsplit(".", 1)[1].lower()

        os.makedirs(current_app.config["UPLOAD_FOLDER"], exist_ok=True)
        save_path = os.path.join(current_app.config["UPLOAD_FOLDER"], unique_name)
        uploaded_file.save(save_path)

        material = Material(
            lesson_id=lesson.id,
            title=title,
            file_path=unique_name,
            file_type=ext,
        )
        db.session.add(material)
        db.session.commit()
        flash("File material uploaded successfully!", "success")

    elif video_link:
        if not (video_link.startswith("http://") or video_link.startswith("https://")):
            flash("Video link must start with http:// or https://", "danger")
            return redirect(url_for("lessons.view_lesson", lesson_id=lesson.id))

        material = Material(
            lesson_id=lesson.id,
            title=title,
            file_path=video_link,
            file_type="video_link",
        )
        db.session.add(material)
        db.session.commit()
        flash("Video link added successfully!", "success")

    return redirect(url_for("lessons.view_lesson", lesson_id=lesson.id))


# 7. Material view/download karna
@lessons_bp.route("/materials/<int:material_id>/download")
@login_required
def download_material(material_id):
    material = db.get_or_404(Material, material_id)
    course = material.lesson.course

    if current_user.role == "student":
        enrolled = Enrollment.query.filter_by(
            student_id=current_user.id, course_id=course.id
        ).first()
        if not enrolled:
            abort(403)
    elif current_user.role == "teacher" and course.teacher_id != current_user.id:
        abort(403)

    if material.file_type == "video_link":
        return redirect(material.file_path)

    return send_from_directory(
        current_app.config["UPLOAD_FOLDER"],
        material.file_path,
        as_attachment=(request.args.get("download") == "1"),
    )


# 8. Material delete karna
@lessons_bp.route("/materials/<int:material_id>/delete", methods=["POST"])
@role_required("teacher")
def delete_material(material_id):
    material = db.get_or_404(Material, material_id)
    lesson = material.lesson
    course = lesson.course

    if course.teacher_id != current_user.id:
        abort(403)

    if material.file_type != "video_link":
        full_path = os.path.join(current_app.config["UPLOAD_FOLDER"], material.file_path)
        if os.path.exists(full_path):
            os.remove(full_path)

    db.session.delete(material)
    db.session.commit()

    flash("Material deleted successfully.", "info")
    return redirect(url_for("lessons.view_lesson", lesson_id=lesson.id))
