from datetime import datetime, timezone
from flask import render_template, redirect, url_for, flash, request, abort
from flask_login import current_user
from app.enrollments import enrollments_bp
from app.decorators import role_required
from app.extensions import db
from app.models import Course, Enrollment


# 1. Student: Simple Enrollment Request (no profile block, no duplicate allowed)
@enrollments_bp.route("/courses/<int:course_id>/enroll", methods=["POST"])
@role_required("student")
def enroll(course_id):
    course = db.get_or_404(Course, course_id)

    existing = Enrollment.query.filter_by(
        student_id=current_user.id, course_id=course.id
    ).first()

    if existing:
        if existing.status == "active":
            flash("You are already enrolled in this course.", "info")
        elif existing.status == "pending":
            flash("Your request is already pending teacher approval.", "warning")
        else:
            flash("Your previous request for this course was rejected.", "danger")
        return redirect(url_for("courses.course_detail", course_id=course.id))

    enrollment = Enrollment(
        student_id=current_user.id,
        course_id=course.id,
        status="pending",
    )
    db.session.add(enrollment)
    db.session.commit()

    flash("Enrollment request sent! Wait for the teacher to approve it.", "success")
    return redirect(url_for("courses.course_detail", course_id=course.id))


# 2. Student: My Courses (shows Pending / Enrolled / Rejected)
@enrollments_bp.route("/my-courses")
@role_required("student")
def my_courses():
    enrollments = (
        Enrollment.query.filter_by(student_id=current_user.id)
        .order_by(Enrollment.enrolled_at.desc())
        .all()
    )
    return render_template("enrollments/my_courses.html", enrollments=enrollments)


# 3. Teacher: Enrollment Requests Page (Pending, Approved, Rejected)
@enrollments_bp.route("/requests")
@role_required("teacher")
def teacher_requests():
    my_courses = Course.query.filter_by(teacher_id=current_user.id).all()
    course_ids = [c.id for c in my_courses]

    all_requests = (
        Enrollment.query.filter(Enrollment.course_id.in_(course_ids))
        .order_by(Enrollment.enrolled_at.desc())
        .all()
        if course_ids
        else []
    )

    pending = [r for r in all_requests if r.status == "pending"]
    approved = [r for r in all_requests if r.status == "active"]
    rejected = [r for r in all_requests if r.status == "rejected"]

    return render_template(
        "enrollments/teacher_requests.html",
        pending=pending,
        approved=approved,
        rejected=rejected,
    )


# 4. Teacher: Simple Approve / Reject (Approve = direct active access!)
@enrollments_bp.route("/<int:enrollment_id>/review/<action>", methods=["POST"])
@role_required("teacher")
def review_request(enrollment_id, action):
    enrollment = db.get_or_404(Enrollment, enrollment_id)

    if enrollment.course.teacher_id != current_user.id:
        abort(403)

    if action not in ("approve", "reject"):
        abort(400)

    if enrollment.status != "pending":
        flash("This request has already been reviewed.", "warning")
        return redirect(url_for("enrollments.teacher_requests"))

    enrollment.reviewed_at = datetime.now(timezone.utc)
    enrollment.teacher_note = request.form.get("teacher_note", "").strip()

    if action == "approve":
        enrollment.status = "active"
        enrollment.verified_at = datetime.now(timezone.utc)
        flash(f"{enrollment.student.name} is now enrolled in {enrollment.course.title}!", "success")
    else:
        enrollment.status = "rejected"
        flash(f"Rejected {enrollment.student.name}'s request.", "info")

    db.session.commit()
    return redirect(url_for("enrollments.teacher_requests"))


# 5. Teacher: Enrolled students list for a course
@enrollments_bp.route("/courses/<int:course_id>/students")
@role_required("teacher")
def course_students(course_id):
    course = db.get_or_404(Course, course_id)

    if course.teacher_id != current_user.id:
        abort(403)

    enrollments = (
        Enrollment.query.filter_by(course_id=course.id, status="active")
        .order_by(Enrollment.enrolled_at.desc())
        .all()
    )
    return render_template("enrollments/course_students.html", course=course, enrollments=enrollments)
