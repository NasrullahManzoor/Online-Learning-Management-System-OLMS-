from getpass import getpass
from werkzeug.security import generate_password_hash
from app import create_app
from app.extensions import db
from app.models import User


def create_admin():
    app = create_app()

    with app.app_context():
        print("=== Create Admin User ===")
        name = input("Admin Name: ").strip()
        email = input("Admin Email: ").strip().lower()
        password = getpass("Admin Password (typing hidden): ").strip()

        if not name or not email or not password:
            print("Error: Name, email aur password khali nahi ho sakte.")
            return

        # Check karo ke yeh email pehle se maujood to nahi
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            print(f"Email '{email}' pehle se database mein maujood hai.")
            return

        # Password ko hash (encrypt) karke save karo
        admin = User(
            name=name,
            email=email,
            password_hash=generate_password_hash(password),
            role="admin",
        )
        db.session.add(admin)
        db.session.commit()
        print(f"Success! Admin user '{email}' ban gaya hai.")


if __name__ == "__main__":
    create_admin()
