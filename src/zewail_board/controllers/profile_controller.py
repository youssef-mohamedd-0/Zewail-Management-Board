from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from src.zewail_board.controllers.auth_controller import login_required, role_required
from src.zewail_board.repositories.user_repository import UserRepository

profile_bp = Blueprint("profile", __name__)
repo = UserRepository()


@profile_bp.route("/profile", methods=["GET", "POST"])
@login_required
def view_profile():
    user = repo.get_by_id(session["user_id"])
    if not user:
        session.clear()
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        user.name = request.form["name"].strip()
        user.email = request.form["email"].strip()
        new_password = request.form.get("password", "").strip()
        if new_password:
            user.password = new_password

        repo.update_user(user)
        session["user_name"] = user.name
        flash("Profile updated!")
        return redirect(url_for("profile.view_profile"))

    return render_template("profile.html", user=user)


@profile_bp.route("/users")
@role_required("Administrator", "Team Leader")
def list_users():
    user = repo.get_by_id(session["user_id"])
    users = repo.get_all()
    return render_template("profile.html", user=user, users=users)