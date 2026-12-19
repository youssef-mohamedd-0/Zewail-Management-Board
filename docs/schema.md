# Database Schema (Phase 5 - Member 2)

Based on the Phase 3 Design Document (SQLAlchemy + PostgreSQL).
Note: `src/app.py`, `src/extensions.py`, and `src/models/*.py` were not in the attached ZIPs,
so this schema matches the Design Document and must be checked against the merged models.

## Tables
- users (PK: id, UNIQUE: email)
- workspaces (PK: id, FK: owner_id -> users.id)
- workspace_members (PK: id, FK: workspace_id -> workspaces.id, FK: user_id -> users.id)
- boards (PK: id, FK: workspace_id -> workspaces.id)
- board_columns (PK: id, FK: board_id -> boards.id)
- tasks (PK: id, FK: column_id -> board_columns.id, FK: created_by -> users.id)
- task_assignees (PK: id, FK: task_id -> tasks.id, FK: user_id -> users.id)
- comments (PK: id, FK: task_id -> tasks.id, FK: author_id -> users.id)
- notifications (PK: id, FK: user_id -> users.id, FK: task_id -> tasks.id nullable)
- activity_logs (PK: id, FK: user_id -> users.id; item_id is not a DB foreign key)
