from functools import wraps
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from src.zewail_board.repositories.user_repository import UserRepository

auth_bp = Blueprint("auth", __name__)
repo = UserRepository()


def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            flash("Please log in first.")
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)

    return wrapper


def role_required(*roles):
    def decorator(f):
        @wraps(f)
        @login_required
        def wrapper(*args, **kwargs):
            user = repo.get_by_id(session["user_id"])
            if not user or not user.has_role(roles):
                flash("Access denied.")
                return redirect(url_for("profile.view_profile"))
            return f(*args, **kwargs)

        return wrapper

    return decorator


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"].strip()
        email = request.form["email"].strip()
        password = request.form["password"].strip()
        role = request.form.get("role", "Team Member")

        if repo.get_by_email(email):
            flash("Email already registered.")
            return render_template("register.html")

        repo.add_user(name, email, password, role)
        flash("Registration successful!")
        return redirect(url_for("auth.login"))

    return render_template("register.html")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip()
        password = request.form["password"].strip()
        user = repo.get_by_email(email)

        if user and user.password == password:
            session["user_id"] = user.id
            session["user_name"] = user.name
            session["user_role"] = user.role
            return redirect(url_for("profile.view_profile"))

        flash("Invalid email or password.")

    return render_template("login.html")


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login"))