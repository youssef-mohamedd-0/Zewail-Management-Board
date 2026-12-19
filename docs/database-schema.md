# Database Schema Reference

The application uses SQLAlchemy models in `src/models/`. The schema below describes the current production model layer; the SQLAlchemy metadata is the authoritative executable schema.

| Table | Purpose and important fields | Relationships |
|---|---|---|
| `users` | `id`, `name`, unique `email`, `password_hash`, `system_role`, `created_at` | Workspace memberships, task assignments, authored comments, notifications, activity actions |
| `workspaces` | `id`, `name`, `description`, `owner_id`, `created_at` | One owner; many memberships, boards, activity entries |
| `workspace_members` | `id`, `workspace_id`, `user_id`, `role`; unique `(workspace_id, user_id)` | Belongs to one workspace and one user; roles: leader, member, viewer |
| `boards` | `id`, `name`, `description`, `workspace_id`, `created_at` | Belongs to one workspace; has ordered board columns |
| `board_columns` | `id`, `title`, `position`, `board_id` | Belongs to one board; contains tasks |
| `tasks` | `id`, `title`, `description`, `priority`, `due_date`, timestamps, `column_id`, `created_by` | Belongs to one column and creator; many-to-many assignees and labels; has comments, checklist items and notifications |
| `task_assignees` | Composite primary key `task_id`, `user_id` | Many-to-many join between tasks and users |
| `labels` | `id`, `name`, `workspace_id`; unique `(workspace_id, name)` | Workspace-scoped; many-to-many with tasks |
| `task_labels` | Composite primary key `task_id`, `label_id` | Many-to-many join between tasks and labels |
| `comments` | `id`, `task_id`, `author_id`, `body`, timestamps | Belongs to one task and one author |
| `checklist_items` | `id`, `task_id`, `created_by_id`, `text`, `is_completed`, `position` | Belongs to one task and creator |
| `notifications` | `id`, `recipient_id`, nullable `task_id`, `message`, `kind`, `created_at`, `read_at` | Belongs to one recipient; optionally references a task |
| `activity_logs` | `id`, `workspace_id`, `actor_id`, `action`, `entity_type`, `entity_id`, `detail`, `created_at` | Belongs to one workspace and actor |

## Initialization and seed data

`src/app.py` imports all models and initializes the SQLAlchemy extension before calling `db.create_all()` in the application context. `src/seed.py` provides development seed data; inspect its contents and run it only against a disposable development database. Production schema evolution must use migrations (for example Alembic/Flask-Migrate); `create_all()` is not a migration engine.

## Relationship integrity note

`BoardColumn.tasks` is the single canonical one-to-many relationship to the production `Task` model, paired with `Task.column` using `back_populates`. Test fixtures must use `Task` or a distinct relationship name; a second `backref="tasks"` on a fake model collides with the mapped property.
