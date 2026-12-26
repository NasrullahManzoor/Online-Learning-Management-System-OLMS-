from flask import Blueprint

enrollments_bp = Blueprint("enrollments", __name__, url_prefix="/enrollments")

from app.enrollments import routes  # noqa: E402, F401
