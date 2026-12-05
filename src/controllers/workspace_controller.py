from flask import Blueprint, render_template, redirect, url_for, flash, g, abort
from extensions import db
from auth_stub import get_current_user
from forms import WorkspaceForm, EmptyForm
from models import Workspace
from .permissions import require_member, require_leader

bp = Blueprint("workspace", __name__, url_prefix="/workspaces")


@bp.route("/")
def list_workspaces():
    user = get_current_user()
    if user is None:
        abort(401)
    workspaces = Workspace.for_user(user.id)
    return render_template("workspace/list.html", workspaces=workspaces, user=user)


@bp.route("/new", methods=["GET", "POST"])
def create_workspace():
    user = get_current_user()
    if user is None:
        abort(401)

    form = WorkspaceForm()
    if form.validate_on_submit():
        ws = Workspace.create(form.name.data, form.description.data, owner=user)
        db.session.commit()
        flash("Workspace created.", "success")
        return redirect(url_for("workspace.view_workspace", workspace_id=ws.id))

    return render_template("workspace/form.html", form=form, title="New workspace")


@bp.route("/<int:workspace_id>")
@require_member
def view_workspace(workspace_id):
    return render_template(
        "workspace/detail.html",
        workspace=g.workspace,
        membership=g.membership,
    )


@bp.route("/<int:workspace_id>/edit", methods=["GET", "POST"])
@require_leader
def edit_workspace(workspace_id):
    ws = g.workspace
    form = WorkspaceForm(obj=ws)
    if form.validate_on_submit():
        ws.name = form.name.data
        ws.description = form.description.data
        db.session.commit()
        flash("Workspace updated.", "success")
        return redirect(url_for("workspace.view_workspace", workspace_id=ws.id))
    return render_template("workspace/form.html", form=form, title="Edit workspace")


@bp.route("/<int:workspace_id>/delete", methods=["GET", "POST"])
@require_leader
def delete_workspace(workspace_id):
    ws = g.workspace
    form = EmptyForm()
    if form.validate_on_submit():
        db.session.delete(ws)
        db.session.commit()
        flash("Workspace deleted.", "success")
        return redirect(url_for("workspace.list_workspaces"))
    return render_template("workspace/confirm_delete.html", workspace=ws, form=form)