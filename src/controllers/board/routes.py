from flask import Blueprint, render_template, redirect, url_for, flash, g, abort, request
from extensions import db
from forms import BoardForm, ColumnForm, DeleteColumnForm, EmptyForm
from models import Board, Task, ActivityLog, Label
from ..permissions import require_member, require_leader

bp = Blueprint("board", __name__, url_prefix="/workspaces/<int:workspace_id>/boards")


def _get_board(board_id):
    
    board = db.session.get(Board, board_id)
    if board is None or board.workspace_id != g.workspace.id:
        abort(404)
    return board


def _get_column(board, column_id):
    column = board.get_column(column_id)
    if column is None:
        abort(404)
    return column


def _to_board(board):
    return redirect(
        url_for("board.view_board", workspace_id=board.workspace_id, board_id=board.id)
    )


@bp.route("/new", methods=["GET", "POST"])
@require_leader
def create_board(workspace_id):
    form = BoardForm()
    if form.validate_on_submit():
        board = Board.create(g.workspace, form.name.data, form.description.data)
        db.session.flush()
        db.session.add(ActivityLog(workspace_id=g.workspace.id, actor_id=g.user.id, action="created", entity_type="board", entity_id=board.id, detail=f"Created board: {board.name}"))
        db.session.commit()
        flash("Board created.", "success")
        return _to_board(board)
    return render_template(
        "board/form.html", form=form, title="New board", workspace=g.workspace
    )


@bp.route("/<int:board_id>")
@require_member
def view_board(workspace_id, board_id):
    board = _get_board(board_id)
    q = request.args.get('q', '').strip()
    priority = request.args.get('priority', '').strip()
    due = request.args.get('due', '').strip()
    due_date = request.args.get('due_date', '').strip()
    stage_id = request.args.get('stage', type=int)
    label_id = request.args.get('label', type=int)
    tasks = Task.query.join(Task.column).filter_by(board_id=board.id)
    if q: tasks = tasks.filter(Task.title.ilike(f'%{q}%') | Task.description.ilike(f'%{q}%'))
    if priority: tasks = tasks.filter(Task.priority == priority)
    if stage_id: tasks = tasks.filter(Task.column_id == stage_id)
    if label_id: tasks = tasks.join(Task.labels).filter_by(id=label_id)
    if due == 'overdue': tasks = tasks.filter(Task.due_date < __import__('datetime').date.today())
    elif due == 'upcoming': tasks = tasks.filter(Task.due_date >= __import__('datetime').date.today())
    if due_date:
        try: tasks = tasks.filter(Task.due_date == __import__('datetime').datetime.strptime(due_date, '%Y-%m-%d').date())
        except ValueError: abort(400)
    filtered = {c.id: [] for c in board.ordered_columns()}
    for task in tasks.all(): filtered.setdefault(task.column_id, []).append(task)
    return render_template("board/detail.html", board=board, workspace=g.workspace,
        membership=g.membership, column_form=ColumnForm(), empty_form=EmptyForm(),
        filtered_tasks=filtered, search_q=q, selected_priority=priority, selected_due=due, selected_due_date=due_date, selected_stage=stage_id, selected_label=label_id, labels=Label.query.filter_by(workspace_id=g.workspace.id).order_by(Label.name).all(), today=__import__('datetime').date.today())


@bp.route("/<int:board_id>/edit", methods=["GET", "POST"])
@require_leader
def edit_board(workspace_id, board_id):
    board = _get_board(board_id)
    form = BoardForm(obj=board)
    if form.validate_on_submit():
        board.name = form.name.data
        board.description = form.description.data
        db.session.add(ActivityLog(workspace_id=g.workspace.id, actor_id=g.user.id, action="updated", entity_type="board", entity_id=board.id, detail=f"Updated board: {board.name}"))
        db.session.commit()
        flash("Board updated.", "success")
        return _to_board(board)
    return render_template(
        "board/form.html", form=form, title="Edit board", workspace=g.workspace, board=board
    )


@bp.route("/<int:board_id>/delete", methods=["GET", "POST"])
@require_leader
def delete_board(workspace_id, board_id):
    board = _get_board(board_id)
    form = EmptyForm()
    if form.validate_on_submit():
        db.session.add(ActivityLog(workspace_id=g.workspace.id, actor_id=g.user.id, action="deleted", entity_type="board", entity_id=board.id, detail=f"Deleted board: {board.name}"))
        db.session.delete(board)
        db.session.commit()
        flash("Board deleted.", "success")
        return redirect(url_for("workspace.view_workspace", workspace_id=workspace_id))
    return render_template(
        "board/confirm_delete.html", board=board, workspace=g.workspace, form=form
    )



@bp.route("/<int:board_id>/columns/add", methods=["POST"])
@require_leader
def add_column(workspace_id, board_id):
    board = _get_board(board_id)
    form = ColumnForm()
    if form.validate_on_submit():
        board.add_column(form.title.data)
        db.session.commit()
        flash("Stage added.", "success")
    else:
        flash("Stage name is required (max 50 characters).", "danger")
    return _to_board(board)


@bp.route("/<int:board_id>/columns/<int:column_id>/rename", methods=["POST"])
@require_leader
def rename_column(workspace_id, board_id, column_id):
    board = _get_board(board_id)
    column = _get_column(board, column_id)
    form = ColumnForm()
    if form.validate_on_submit():
        column.title = form.title.data
        db.session.commit()
        flash("Stage renamed.", "success")
    else:
        flash("Stage name is required (max 50 characters).", "danger")
    return _to_board(board)


@bp.route("/<int:board_id>/columns/<int:column_id>/move/<direction>", methods=["POST"])
@require_leader
def move_column(workspace_id, board_id, column_id, direction):
    if direction not in ("up", "down"):
        abort(404)
    board = _get_board(board_id)
    column = _get_column(board, column_id)
    if not EmptyForm().validate_on_submit():
        abort(400)
    board.move_column(column, direction)
    db.session.commit()
    return _to_board(board)


@bp.route("/<int:board_id>/columns/<int:column_id>/delete", methods=["GET", "POST"])
@require_leader
def delete_column(workspace_id, board_id, column_id):
    board = _get_board(board_id)
    column = _get_column(board, column_id)
    others = [c for c in board.ordered_columns() if c.id != column.id]

    form = DeleteColumnForm()
    form.destination.choices = [(c.id, c.title) for c in others]

    if form.validate_on_submit():
        destination = board.get_column(form.destination.data) if form.destination.data else None
        try:
            board.delete_column(column, destination)
        except ValueError as error:
            flash(str(error), "danger")
        else:
            db.session.commit()
            flash("Stage deleted.", "success")
            return _to_board(board)

    return render_template(
        "board/column_delete.html",
        board=board,
        column=column,
        form=form,
        workspace=g.workspace,
        others=others,
    )