from functools import wraps
from flask import abort
from flask_login import current_user, login_required


def role_required(*roles):
    """Sirf diye gaye roles (maslan 'teacher', 'admin') ko page kholne ki ijazat deta hai."""
    def decorator(f):
        @wraps(f)
        @login_required
        def wrapper(*args, **kwargs):
            # Agar logged-in user ka role allowed roles mein nahi hai to 403 error do
            if current_user.role not in roles:
                abort(403)
            return f(*args, **kwargs)
        return wrapper
    return decorator
