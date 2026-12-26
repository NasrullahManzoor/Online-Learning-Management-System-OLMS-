from flask import Blueprint

lessons_bp = Blueprint("lessons", __name__, url_prefix="/lessons")

from app.lessons import routes  # noqa: E402, F401
