from flask import Flask, flash, redirect, request, url_for
from flask_login import current_user
from config import Config
from app.extensions import db, migrate, login_manager


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message_category = "warning"

    from app import models  # noqa: F401
    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Saare Blueprints register karo
    from app.auth import auth_bp
    from app.courses import courses_bp
    from app.lessons import lessons_bp
    from app.enrollments import enrollments_bp
    from app.quizzes import quizzes_bp
    from app.progress import progress_bp
    from app.dashboard import dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(courses_bp)
    app.register_blueprint(lessons_bp)
    app.register_blueprint(enrollments_bp)
    app.register_blueprint(quizzes_bp)
    app.register_blueprint(progress_bp)
    app.register_blueprint(dashboard_bp)

    @app.errorhandler(413)
    def file_too_large(e):
        flash("File is too large! Maximum allowed size is 16 MB.", "danger")
        return redirect(request.referrer or "/")

    # Home route: logged in ho to Dashboard, warna seedha Login page
    @app.route("/")
    def home():
        if current_user.is_authenticated:
            return redirect(url_for("dashboard.index"))
        return redirect(url_for("auth.login"))

    return app
