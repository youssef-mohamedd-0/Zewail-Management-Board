# Technical Documentation

## Architecture and MVC mapping

The application is a modular monolith built with Flask. Domain route modules are registered as Blueprints by `controllers.register_blueprints()`.

- **Model:** SQLAlchemy classes in `src/models/` define users, workspaces, memberships, boards, stages, tasks, labels, comments, checklist items, notifications and activity records.
- **Controller:** Flask Blueprints in `src/controllers/` validate requests, enforce membership and role checks, call model operations and select responses.
- **View:** Jinja templates in `src/templates/` render pages and forms. Bootstrap provides responsive layout.

The course brief and Phase 3 design specify Flask. One NFR paragraph in the SRS says Django MVT; the code follows the Flask implementation and maps it to the required MVC responsibilities.

## Main routes

| Area | Routes | Purpose |
|---|---|---|
| Accounts | `GET/POST /register`, `GET/POST /login`, `POST /logout` | Registration and session management |
| Profile | `GET/POST /profile`, `GET/POST /profile/password` | Profile and password management |
| Administration | `GET/POST /admin/users` | System-level account role management; does not bypass workspace membership |
| Workspaces | `/workspaces/`, `/workspaces/new`, `/workspaces/<id>` | Workspace lifecycle and member listing |
| Membership | `/workspaces/<id>/members/add`, `/<user_id>/remove`, `/<user_id>/role` | Add/remove members and change workspace roles |
| Boards | `/workspaces/<id>/boards/new`, `/<board_id>`, `/<board_id>/edit`, `/<board_id>/delete` | Board lifecycle |
| Stages | `/<board_id>/columns/add`, `/<column_id>/rename`, `/<column_id>/move/<direction>`, `/<column_id>/delete` | Kanban stage management |
| Tasks | `/workspaces/<id>/boards/<board_id>/tasks/new`, `/workspaces/<id>/tasks/<task_id>` | Task lifecycle and details |
| Task collaboration | `/workspaces/<id>/tasks/<task_id>/comments`, `/checklist`, `/checklist/<item_id>/edit`, `/checklist/<item_id>/toggle`, `/move` | Comments, checklist items and stage movement |
| Notifications | `/notifications`, `/notifications/<id>/read`, `/notifications/read-all` | Inbox and read state |
| Activity | `/workspaces/<id>/activity` | Workspace activity history |

## Data model

The main tables are `users`, `workspaces`, `workspace_members`, `boards`, `board_columns`, `tasks`, `task_assignees`, `labels`, `task_labels`, `comments`, `checklist_items`, `notifications` and `activity_logs`. Tasks belong to one board column, may have multiple assignees and labels, and may contain comments and checklist items. Workspace membership is a separate many-to-many association with a role.

## Configuration

`APP_ENV` selects development, testing or production configuration. `SECRET_KEY` and `DATABASE_URL` are environment settings. SMTP uses optional `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD` and `SMTP_FROM` values. Passwords are stored using Werkzeug's salted password hashing.

## Scheduled reminders

Run `python src/reminders.py` at least once per minute using the host scheduler to meet the intended one-minute reminder window. Opening the inbox also checks for due reminders. The script avoids duplicate reminders for the same recipient/task/day. Configure SMTP to enable email delivery; in-app notifications do not depend on SMTP.

## Known limitations

- FR-20 attachments are excluded from version 1.0 pending the team's scope decision.
- `db.create_all()` does not migrate an existing database. Use migrations for schema changes.
- SMTP delivery and NFR thresholds must be verified in the deployment environment; no delivery or performance measurements are claimed by this archive.
