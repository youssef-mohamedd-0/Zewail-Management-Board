from flask import Blueprint, render_template, redirect, url_for, flash, g, abort
from extensions import db
from auth_stub import get_current_user
from forms import WorkspaceForm, EmptyForm, AddMemberForm, RoleForm
from models import Workspace, User, WorkspaceMember, ActivityLog, BoardColumn
from ..permissions import require_member, require_leader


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
        db.session.flush()
        db.session.add(ActivityLog(workspace_id=ws.id, actor_id=user.id, action="created", entity_type="workspace", entity_id=ws.id, detail=f"Created workspace: {ws.name}"))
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
        add_form=AddMemberForm(),
        remove_form=EmptyForm(),
        role_form=RoleForm(),
    )



@bp.route("/<int:workspace_id>/edit", methods=["GET", "POST"])
@require_leader
def edit_workspace(workspace_id):
    ws = g.workspace
    form = WorkspaceForm(obj=ws)
    if form.validate_on_submit():
        ws.name = form.name.data
        ws.description = form.description.data
        db.session.add(ActivityLog(workspace_id=ws.id, actor_id=g.user.id, action="updated", entity_type="workspace", entity_id=ws.id, detail=f"Updated workspace: {ws.name}"))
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



@bp.route("/<int:workspace_id>/members/add", methods=["POST"])
@require_leader
def add_member(workspace_id):
    ws = g.workspace
    form = AddMemberForm()

    if not form.validate_on_submit():
        flash("Please enter the member's email address.", "danger")
        return redirect(url_for("workspace.view_workspace", workspace_id=ws.id))

    target = User.find_by_email(form.email.data)
    if target is None:
        flash("No registered user with this email.", "danger")
    elif ws.get_member(target.id) is not None:
        flash(f"{target.name} is already a member of this workspace.", "warning")
    else:
        ws.members.append(
            WorkspaceMember(user_id=target.id, role=WorkspaceMember.MEMBER)
        )
        db.session.add(ActivityLog(workspace_id=ws.id, actor_id=g.user.id, action="member_added", entity_type="membership", entity_id=target.id, detail=f"Added {target.name} to workspace"))
        db.session.commit()
        flash(f"{target.name} was added to the workspace.", "success")

    return redirect(url_for("workspace.view_workspace", workspace_id=ws.id))


@bp.route("/<int:workspace_id>/members/<int:user_id>/remove", methods=["POST"])
@require_leader
def remove_member(workspace_id, user_id):
    ws = g.workspace
    form = EmptyForm()

    if not form.validate_on_submit():
        abort(400)

    target = ws.get_member(user_id)
    if target is None:
        flash("Member not found in this workspace.", "danger")
    elif user_id == ws.owner_id:
        flash("The workspace owner cannot be removed.", "danger")
    else:
        db.session.add(ActivityLog(workspace_id=ws.id, actor_id=g.user.id, action="member_removed", entity_type="membership", entity_id=target.user_id, detail=f"Removed {target.user.name} from workspace"))
        # A removed member must not remain assigned to work in a workspace they can no longer access.
        for board in ws.boards:
            for column in board.columns:
                for task in column.tasks:
                    if target.user in task.assignees:
                        task.assignees.remove(target.user)
        db.session.delete(target)
        db.session.commit()
        flash("Member removed.", "success")
        if user_id == g.user.id:
            return redirect(url_for("workspace.list_workspaces"))

    return redirect(url_for("workspace.view_workspace", workspace_id=ws.id))


@bp.route("/<int:workspace_id>/members/<int:user_id>/role", methods=["POST"])
@require_leader
def change_role(workspace_id, user_id):
    ws = g.workspace
    form = RoleForm()

    if not form.validate_on_submit():
        flash("Please choose a valid role.", "danger")
        return redirect(url_for("workspace.view_workspace", workspace_id=ws.id))

    target = ws.get_member(user_id)
    if target is None:
        flash("Member not found in this workspace.", "danger")
    elif user_id == ws.owner_id:
        flash("The workspace owner's role cannot be changed.", "danger")
    else:
        target.role = form.role.data
        db.session.add(ActivityLog(workspace_id=ws.id, actor_id=g.user.id, action="role_changed", entity_type="membership", entity_id=target.user_id, detail=f"Changed {target.user.name}'s role to {target.role}"))
        db.session.commit()
        flash(f"{target.user.name} is now {target.role}.", "success")

    return redirect(url_for("workspace.view_workspace", workspace_id=ws.id))