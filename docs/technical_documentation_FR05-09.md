# Technical Documentation: Workspaces, Boards and Application Setup (FR-05 to FR-09)

## 1. Architecture and MVC structure

The system is a modular monolith built with Flask, SQLAlchemy and Jinja2. One Flask application is created by the factory `create_app(config_name)` in `src/app.py`, and each domain is a Flask Blueprint registered in one place.

| Layer | Location | Contents for FR-05 to FR-09 |
|---|---|---|
| Model | `src/models/` | `User`, `Workspace`, `WorkspaceMember`, `Board`, `BoardColumn` |
| View | `src/templates/` | `workspace/` (list, detail, form, confirm_delete), `board/` (detail, form, confirm_delete, column_delete), `base.html` |
| Controller | `src/controllers/` | `workspace/routes.py` (Blueprint `workspace`), `board/routes.py` (Blueprint `board`), `permissions.py` (shared access decorators) |

Supporting modules: `src/forms.py` (Flask-WTF forms), `src/extensions.py` (the `db` object), `src/config.py` (config classes), `src/auth_stub.py` (test-compatible current-user adapter; production requests use Flask-Login sessions).

Rules kept by the code: views contain presentation only; controllers validate input, check permissions and call the models; business rules live in the models (for example `Board.create`, `Board.delete_column`, `WorkspaceMember.is_leader`).

## 2. Application factory and configuration (Bonus 1A, 1B)

`create_app(config_name=None, overrides=None)`:

1. Resolves the config name (argument, then the `APP_ENV` variable, then `development`).
2. Loads the class from `CONFIGS` in `config.py` and calls `validate()` (fails fast).
3. Creates the `Flask` object, applies `app.config.from_object(...)`, then the optional `overrides` dictionary.
4. Initialises extensions (`db.init_app(app)`), imports the models, and calls `register_blueprints(app)`.
5. Creates the tables and registers the `/` route.

No application object exists at import time, so every call returns an independent app (this is what makes isolated tests possible).

| Config class | Use | Database | Notes |
|---|---|---|---|
| `DevelopmentConfig` | local work | `DATABASE_URL`, default `sqlite:///dev.db` | `DEBUG=True`, insecure fallback secret |
| `TestingConfig` | pytest | `sqlite:///:memory:` | `TESTING=True`, CSRF disabled |
| `ProductionConfig` | deployment | `DATABASE_URL` (required) | `SECRET_KEY` and `DATABASE_URL` required, secure session cookies |

Blueprint modularisation: each domain is a sub-package (`controllers/workspace/`, `controllers/board/`) that owns one Blueprint. `controllers/__init__.py::register_blueprints` is the only place that lists them, so a new domain (auth, task, comment, notification, profile) is added by appending one line to `_blueprints()`.

Design trade-offs: the factory adds one level of indirection and requires `import models` inside the function to avoid circular imports, but it removes global state and gives separate Dev/Test/Prod settings. Blueprints keep route files small and reduce merge conflicts between branches, at the cost of prefixed endpoint names such as `workspace.view_workspace`.

## 3. Setup and run

```
pip install -r requirements.txt
cp .env.example .env          # edit SECRET_KEY / DATABASE_URL
python src/run.py             # http://127.0.0.1:5000
# Optional seed data: set SEED_PASSWORD (8+ chars), then run python src/seed.py
```

Tests (from the repository root): `python -m pytest -q`.

Environment variables: `APP_ENV` (development, testing, production), `SECRET_KEY`, `DATABASE_URL`.

## 4. Endpoints

All state-changing endpoints use POST with a CSRF token. Roles: *member* = any workspace member, *leader* = workspace leader. A non-member receives 404, a member without leader rights receives 403.

| Method | Path | Access | FR | Purpose |
|---|---|---|---|---|
| GET | `/workspaces/` | logged-in user | FR-05 | List my workspaces |
| GET, POST | `/workspaces/new` | logged-in user | FR-05 | Create workspace (creator becomes leader) |
| GET | `/workspaces/<id>` | member | FR-05 | View workspace, members, boards |
| GET, POST | `/workspaces/<id>/edit` | leader | FR-05 | Edit name and description |
| GET, POST | `/workspaces/<id>/delete` | leader | FR-05 | Confirm and delete (cascades to members and boards) |
| POST | `/workspaces/<id>/members/add` | leader | FR-06 | Add a registered user by email |
| POST | `/workspaces/<id>/members/<user_id>/remove` | leader | FR-06 | Remove member (owner protected) |
| POST | `/workspaces/<id>/members/<user_id>/role` | leader | FR-07 | Set role: leader, member or viewer |
| GET, POST | `/workspaces/<id>/boards/new` | leader | FR-08 | Create board with default stages |
| GET | `/workspaces/<id>/boards/<board_id>` | member | FR-08 | View board |
| GET, POST | `/workspaces/<id>/boards/<board_id>/edit` | leader | FR-08 | Edit board |
| GET, POST | `/workspaces/<id>/boards/<board_id>/delete` | leader | FR-08 | Confirm and delete board |
| POST | `.../boards/<board_id>/columns/add` | leader | FR-09 | Add stage |
| POST | `.../columns/<column_id>/rename` | leader | FR-09 | Rename stage |
| POST | `.../columns/<column_id>/move/<up\|down>` | leader | FR-09 | Reorder stage |
| GET, POST | `.../columns/<column_id>/delete` | leader | FR-09 | Delete stage; tasks must be moved to a destination stage |

## 5. Database schema (tables used by FR-05 to FR-09)

Table and column names follow the Phase 3 data dictionary.

| Table | Columns | Keys and constraints |
|---|---|---|
| `users` | id, name, email, password_hash, created_at | PK id; email unique |
| `workspaces` | id, name, description, owner_id, created_at | PK id; FK owner_id to users |
| `workspace_members` | id, workspace_id, user_id, role | PK id; FKs to workspaces and users; unique (workspace_id, user_id) |
| `boards` | id, name, description, workspace_id, created_at | PK id; FK workspace_id |
| `board_columns` | id, title, position, board_id | PK id; FK board_id |

Cascades: deleting a workspace deletes its memberships and boards; deleting a board deletes its columns (`cascade="all, delete-orphan"`).

## 6. Key technical decisions and assumptions

- Authorization is checked on the server for every protected route by the `require_member` and `require_leader` decorators in `controllers/permissions.py`; both load the workspace and the membership. A board or stage id from another workspace returns 404.
- The workspace owner cannot be removed and the owner's role cannot be changed; a member cannot grant themselves a higher role because only leaders reach the role endpoint (FR-07).
- A board always keeps at least one stage; the default stages To Do, In Progress and Done are created with the board (FR-09).
- Deleting a stage that contains tasks requires a valid destination stage of the same board; otherwise nothing is changed (FR-09).
- Assumption: `auth_stub.get_current_user()` stands in for Flask-Login until the authentication module is merged; only that function needs to change, because controllers read the user through it.
- Assumption: `db.create_all()` creates the schema on start; a migration tool is not used in this release.

## 7. Tests for this part

`tests/test_workspaces.py` and `tests/test_roles_boards.py` cover FR-05 to FR-09 through the Flask test client. `tests/test_app_factory.py` adds three unit tests: named configs applied with independent apps, blueprint registration and the `/` redirect, and production config validation with unknown-config rejection.
