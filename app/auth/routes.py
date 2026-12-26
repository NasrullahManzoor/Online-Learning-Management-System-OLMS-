from flask import flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user
from app.auth import auth_bp
from app.extensions import db
from app.models import User


def _redirect_after_login():
    if current_user.role == "teacher":
        return redirect(url_for("dashboard.teacher_dashboard"))
    if current_user.role == "admin":
        return redirect(url_for("dashboard.admin_dashboard"))
    return redirect(url_for("dashboard.student_dashboard"))


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return _redirect_after_login()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        role = request.form.get("role", "student").strip().lower()

        if role not in ("student", "teacher"):
            role = "student"

        if not name or not email or not password:
            flash("Name, email aur password lazmi hain.", "danger")
            return render_template("auth/register.html")

        if User.query.filter_by(email=email).first():
            flash("Yeh email pehle se registered hai.", "warning")
            return render_template("auth/register.html")

        user = User(name=name, email=email, role=role)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash("Account ban gaya! Ab login karein.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return _redirect_after_login()

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()
        if user and user.check_password(password):
            login_user(user)
            flash("Welcome back!", "success")
            next_page = request.args.get("next")
            if next_page:
                return redirect(next_page)
            return _redirect_after_login()

        flash("Invalid email ya password.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Aap successfully logout ho gaye hain.", "info")
    return redirect(url_for("auth.login"))
