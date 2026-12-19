# Data Dictionary (Phase 5 - Member 2)

Matches the Phase 3 Design Document Data Dictionary. Uses BoardColumn (never Stage).

| Table | Column | Type | Key | Notes |
| --- | --- | --- | --- | --- |
| users | id | INT | PK | User ID |
| users | name | VARCHAR(100) | - | User name |
| users | email | VARCHAR(255) | UQ | Unique login email |
| users | password_hash | VARCHAR(255) | - | Salted password hash |
| users | created_at | DATETIME | - | Creation time |
| workspaces | id | INT | PK | Workspace ID |
| workspaces | name | VARCHAR(150) | - | Workspace name |
| workspaces | description | TEXT | - | Description |
| workspaces | owner_id | INT | FK -> users.id | Owner |
| workspaces | created_at | DATETIME | - | Creation time |
| workspace_members | id | INT | PK | Membership ID |
| workspace_members | workspace_id | INT | FK -> workspaces.id | Workspace |
| workspace_members | user_id | INT | FK -> users.id | Member |
| workspace_members | role | VARCHAR(30) | - | Workspace role |
| boards | id | INT | PK | Board ID |
| boards | name | VARCHAR(100) | - | Board name |
| boards | description | TEXT | - | Description |
| boards | workspace_id | INT | FK -> workspaces.id | Workspace |
| boards | created_at | DATETIME | - | Creation time |
| board_columns | id | INT | PK | Column ID |
| board_columns | title | VARCHAR(50) | - | Column title |
| board_columns | position | INT | - | Column order |
| board_columns | board_id | INT | FK -> boards.id | Board |
| tasks | id | INT | PK | Task ID |
| tasks | title | VARCHAR(150) | - | Task title |
| tasks | description | TEXT | - | Description |
| tasks | priority | VARCHAR(20) | - | Priority |
| tasks | due_date | DATE | - | Due date |
| tasks | column_id | INT | FK -> board_columns.id | Current column |
| tasks | created_by | INT | FK -> users.id | Creator |
| tasks | created_at | DATETIME | - | Creation time |
| task_assignees | id | INT | PK | Assignment ID |
| task_assignees | task_id | INT | FK -> tasks.id | Task |
| task_assignees | user_id | INT | FK -> users.id | Assignee |
| comments | id | INT | PK | Comment ID |
| comments | content | TEXT | - | Comment text |
| comments | task_id | INT | FK -> tasks.id | Task |
| comments | author_id | INT | FK -> users.id | Author |
| comments | created_at | DATETIME | - | Creation time |
| notifications | id | INT | PK | Notification ID |
| notifications | user_id | INT | FK -> users.id | Recipient |
| notifications | task_id | INT | FK -> tasks.id | Optional task |
| notifications | message | TEXT | - | Message |
| notifications | is_read | BOOLEAN | - | Read flag |
| notifications | created_at | DATETIME | - | Creation time |
| activity_logs | id | INT | PK | Log ID |
| activity_logs | user_id | INT | FK -> users.id | Actor |
| activity_logs | action | VARCHAR(100) | - | Action name |
| activity_logs | item_type | VARCHAR(50) | - | Target type |
| activity_logs | item_id | INT | - | Target ID (no FK) |
| activity_logs | created_at | DATETIME | - | Event time |
