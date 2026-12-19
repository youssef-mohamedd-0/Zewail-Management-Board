# Zewail Management Board — User Manual

## 1. Create an account and sign in

1. Open the application root URL and choose **Register**.
2. Enter your name, a valid email address, and a password of at least eight characters; confirm the password.
3. Submit the form. A successful registration creates the account and signs you in.
4. Existing users can sign in with their email and password. Use **Log out** to end the session.

## 2. Manage your profile

Open **Profile** to update your display name. Use **Change password** to enter the current password and a new password twice. Passwords are stored as salted hashes, not readable text.

## 3. Workspaces and members

A workspace is a private project area. Create one from the workspace list. The creator becomes its leader. Leaders can edit or delete the workspace, add registered users by email, remove members, and change workspace roles (Leader, Member, Viewer). A removed user immediately loses workspace access. A workspace owner cannot be removed or demoted.

- **Leader:** manages workspace membership, roles, boards and stages; creates and assigns tasks.
- **Member:** views the workspace and boards, works on tasks, comments, and moves tasks assigned to them.
- **Viewer:** read-only access to workspace and task information.

## 4. Boards and Kanban stages

Open a workspace and choose a board, or create a board as a leader. New boards start with **To Do**, **In Progress**, and **Done**. Leaders can add, rename, reorder, and delete stages. If a stage contains tasks, select a destination stage before deleting it; tasks are moved rather than orphaned. A board must retain at least one stage.

## 5. Tasks

Members with edit permission can create tasks with a title, description, priority (Low, Medium, High, Urgent), due date, labels, and available assignees. Leaders can assign one or more workspace members. A member cannot assign work to other users. Open a task card to see details, checklist, and comments. Edit task details from the task page. Move a task using the stage selector on the board; only leaders or the task's assignees can move it. Overdue tasks are visually marked.

Use the board filters to search task title/description and filter by stage, priority, label, exact due date, overdue, or upcoming. Clear filters to restore the board view.

## 6. Checklists and comments

On a task detail page, add checklist items, mark them complete/incomplete, and edit their text using the inline edit field. Workspace members with task access can comment. Comment authors can edit or delete their own comments. New comments notify task assignees other than the author.

## 7. Notifications and activity

Open **Notifications** to review your notifications. You can filter to unread items and mark an individual item or all items as read. Assignment and comment events create in-app notifications; due-date reminders are generated for tasks due today or tomorrow when the notification inbox is opened. Optional email delivery requires SMTP configuration. Workspace **Activity** shows recent recorded task, comment, board and membership actions to authorized members.

For unattended due-date reminders, schedule `python src/reminders.py` at least once per minute in the deployment environment. The script is safe to run repeatedly and avoids duplicate reminders for the same recipient/task/day.

## 8. Troubleshooting

- If you cannot open a workspace, confirm that you are signed in and are a current member.
- A 403 response means your workspace role does not permit the requested action; a 404 can mean the workspace or item does not exist or is not visible to you.
- If email does not arrive, verify `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM`, and optional SMTP credentials. In-app notifications do not require SMTP.
- If the database schema changes, use a migration process or a clean development database. `create_all()` does not alter existing tables.
