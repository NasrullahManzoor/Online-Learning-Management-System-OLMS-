# PROJECT.md: Online Learning Management System (LMS)

> AI assistant: read this whole file before doing anything. It is the single source of truth for this project.
> The user is a 5th-semester Computer Science student (FUUAST, Islamabad) building this as a university project with a partner.
> The user must be able to explain every part of the code in a viva, so keep the code simple and explain it.

---

## 1. Project Overview

An Online Learning Management System where:
- Teachers create courses and lessons, upload learning materials and create quizzes.
- Students register, enrol in courses, study lessons, attempt quizzes and see their progress.
- Admin manages users and monitors the system.

Core features (from the project brief): create courses and lessons, enrol students, provide learning materials, conduct quizzes, track student progress.

## 2. Tech Stack (do not change)

| Part | Technology |
|---|---|
| Backend | Python 3, Flask |
| Database | MySQL (database name: `lms_db`) |
| ORM | Flask-SQLAlchemy, Flask-Migrate |
| MySQL driver | PyMySQL (connection string `mysql+pymysql://...`) |
| Auth | Flask-Login, password hashing with `werkzeug.security` |
| Frontend | Jinja2 templates, HTML, CSS, JavaScript, Bootstrap 5 (CDN) |
| Config | `python-dotenv` (`.env` file for secrets) |

Frontend is server-rendered Flask templates (no React, no separate frontend project).

## 3. User Roles

| Role | Can do |
|---|---|
| `admin` | Manage users, view all courses, see system totals |
| `teacher` | Create/edit/delete own courses, lessons, materials, quizzes; see enrolled students and their progress |
| `student` | Browse courses, enrol, view lessons/materials of enrolled courses, attempt quizzes, see own progress |

Public registration creates `student` or `teacher` accounts (the user chooses at sign-up). Admin is created manually (a seed script or a direct DB insert).

## 4. Folder Structure (follow exactly)

```
lms-project/
├── PROJECT.md
├── .env                  # secrets, never share
├── .gitignore
├── requirements.txt
├── config.py
├── run.py                # starts the app
└── app/
    ├── __init__.py       # create_app(), registers blueprints
    ├── extensions.py     # db, migrate, login_manager
    ├── models.py         # all 9 tables
    ├── decorators.py     # role_required(...)
    ├── auth/             # register, login, logout
    │   ├── __init__.py
    │   └── routes.py
    ├── courses/
    ├── lessons/
    ├── enrollments/
    ├── quizzes/
    ├── progress/
    ├── dashboard/
    ├── templates/
    │   ├── base.html     # navbar + Bootstrap, all pages extend this
    │   ├── auth/
    │   ├── courses/
    │   ├── lessons/
    │   ├── quizzes/
    │   └── dashboard/
    └── static/
        ├── css/
        ├── js/
        └── uploads/      # uploaded materials
```

Rule: each feature is a Flask **Blueprint** in its own folder (`__init__.py` + `routes.py`). Do not put everything in one file.

## 5. Database Design (9 tables)

Use these exact table and column names.

| Table | Columns |
|---|---|
| `users` | id, name, email (unique), password_hash, role (admin/teacher/student), created_at |
| `courses` | id, title, description, teacher_id (FK users), created_at |
| `lessons` | id, course_id (FK), title, content, order_no |
| `materials` | id, lesson_id (FK), title, file_path, file_type |
| `enrollments` | id, student_id (FK users), course_id (FK), enrolled_at. Unique (student_id, course_id) |
| `quizzes` | id, course_id (FK), title, total_marks |
| `questions` | id, quiz_id (FK), question_text, option_a, option_b, option_c, option_d, correct_option ('a'/'b'/'c'/'d') |
| `quiz_attempts` | id, student_id (FK), quiz_id (FK), score, attempted_at |
| `lesson_progress` | id, student_id (FK), lesson_id (FK), completed (bool), completed_at. Unique (student_id, lesson_id) |

Relationships: one teacher has many courses; one course has many lessons and quizzes; one lesson has many materials; one quiz has many questions; students and courses are many-to-many through `enrollments`.

## 6. Business Rules

- Passwords are always stored hashed. Never store plain text.
- Every protected page needs login. Role checks are done on the **server** with a `role_required` decorator, not only by hiding buttons.
- A teacher can edit/delete only their own courses, lessons and quizzes.
- A student can open lessons, materials and quizzes only of courses they are enrolled in.
- A student cannot enrol in the same course twice.
- Quiz marking is done on the server by comparing answers with `correct_option`. Never send correct answers to the browser before submission.
- Course progress % = completed lessons / total lessons in that course x 100.
- Uploaded files go to `app/static/uploads/`. Allow only pdf, doc, docx, ppt, pptx, png, jpg, txt. Use `secure_filename`.
- Use flash messages for success and error feedback.
- Validate form input (empty fields, duplicate email, etc.).

## 7. Rules for the AI Assistant

1. Build **only the module the user asks for**. Do not build ahead.
2. Before writing code, list the files you will create or change.
3. Do not change or rewrite working code from earlier modules unless the user asks. If a change is truly needed, say what and why first.
4. Keep the code simple and beginner-friendly, with short comments. Prefer clarity over clever tricks.
5. After the code, always give: (a) how to run it, (b) how to test it step by step, (c) a short explanation (5-6 lines) of how the module works, for the viva.
6. Use the exact folder structure and table names above.
7. Read secrets (DB password, SECRET_KEY) from `.env`, never hard-code them.
8. Keep `requirements.txt` updated when a new library is used.
9. If something in this file is unclear, ask one short question instead of guessing.

## 8. Modules (build in this order)

Tick `[x]` when a module is finished and tested.

- [ ] **Module 1: Project setup + MySQL connection**
  Create folder structure, `config.py`, `.env` loading, `extensions.py`, `create_app()`, `run.py`, `base.html` with Bootstrap navbar. Home page shows "Hello LMS". Confirm the app connects to `lms_db`.

- [ ] **Module 2: Database models**
  Write all 9 tables in `models.py` with relationships. Set up Flask-Migrate and create the tables in MySQL (`flask db init`, `migrate`, `upgrade`). Add a small script to create an admin user.

- [ ] **Module 3: Authentication and roles**
  Register (name, email, password, role student/teacher), login, logout with Flask-Login, password hashing, `role_required` decorator, navbar that changes by role.

- [ ] **Module 4: Courses**
  Teacher: create, edit, delete own courses. Everyone logged in: list all courses and view course details. Simple search by title.

- [ ] **Module 5: Lessons and enrolment**
  Teacher: add, edit, delete, reorder lessons inside own course. Student: enrol in a course, see "My Courses". Teacher: see list of enrolled students for their course. Students see lessons only after enrolling.

- [ ] **Module 6: Learning materials**
  Teacher uploads files (and optional video link) to a lesson. Enrolled students view or download them. Validate file type and size.

- [ ] **Module 7: Quizzes**
  Teacher: create a quiz for a course, add/edit/delete MCQ questions. Student: attempt quiz, auto-marking on the server, save score in `quiz_attempts`, show result page and past attempts.

- [ ] **Module 8: Progress tracking**
  Student marks a lesson as completed. Show course progress % (progress bar) and quiz score history. Teacher sees each enrolled student's progress for their course.

- [ ] **Module 9: Dashboards**
  Student dashboard (my courses, progress, recent quiz scores). Teacher dashboard (my courses, number of students, average quiz score). Admin dashboard (total users, courses, enrolments; manage users).

- [ ] **Module 10: Polish and final testing**
  Consistent Bootstrap design, error pages (404, 403), flash messages everywhere, input validation, test all three roles end to end, README with run instructions.

## 9. How to Run (update if it changes)

```
venv\Scripts\activate
pip install -r requirements.txt
flask db upgrade
python run.py
```
App runs at http://127.0.0.1:5000

## 10. Current Status

Last finished module: none yet
Currently working on: Module 1
Known issues: none

## 11. Prompt Template (copy, paste, change the module number)

```
Read PROJECT.md fully. Now build ONLY Module [NUMBER]: [MODULE NAME].
First list the files you will create or change, then write the code.
At the end tell me: how to run it, how to test it step by step,
and a short explanation of how it works for my viva.
```

If there is an error, use:

```
I get this error when I do [what you did]:
[paste the full error here]
Fix it without breaking the earlier modules.
```
