# SRS Feature Traceability (implementation update)

| SRS requirement | Main implementation | Status in this archive |
|---|---|---|
| FR-01 Registration | `controllers/auth_routes.py`, `models/user.py` | Implemented |
| FR-02 Login/logout | `controllers/auth_routes.py`, Flask-Login | Implemented |
| FR-03 Role-based access | `controllers/permissions.py`, workspace membership roles, system admin role | Implemented; workspace membership is still required for private data |
| FR-04 Profile/password | `controllers/auth_routes.py` | Implemented |
| FR-05 Workspace CRUD | `controllers/workspace/routes.py` | Implemented |
| FR-06 Add/remove members | `controllers/workspace/routes.py` | Implemented |
| FR-07 Workspace roles | `controllers/workspace/routes.py` | Implemented |
| FR-08 Board CRUD | `controllers/board/routes.py` | Implemented |
| FR-09 Stage customization | `models/board.py`, `controllers/board/routes.py` | Implemented |
| FR-10 Task CRUD | `controllers/task_controller.py` | Implemented |
| FR-11 Multi-member assignment | `Task.assignees`, task forms/controllers | Implemented; leader-only assignment |
| FR-12 Priority/due dates | Task form/model, due reminders | Implemented; reminder generation occurs when a user opens notifications |
| FR-13 Task movement | Task move route and board selector | Implemented |
| FR-14 Labels | `Label`, task form/controller | Implemented |
| FR-15 Search/filter | Board view query parameters | Implemented: text, stage, priority, exact due date, overdue/upcoming and label filtering |
| FR-16 Checklists | `ChecklistItem`, task detail routes | Implemented: add, edit text, and toggle completion |
| FR-17 Comments | `Comment`, task detail routes | Implemented; author can delete own comment |
| FR-18 Notifications | `Notification`, inbox and SMTP adapter | Implemented in-app; optional SMTP with three bounded attempts |
| FR-19 Activity log | `ActivityLog`, task/workspace/board controllers | Implemented for core task, comment, checklist, board and membership actions |
| FR-20 Attachments | Not included | Deliberately excluded: provisional SRS requirement conflicts with version 1.0 scope notes |

## Notes requiring team verification
- The SRS contains a Django MVT wording in NFR-05, while the course brief and Phase 3 design specify Flask. The implementation follows Flask and maps MVC responsibilities to SQLAlchemy Models, Jinja Views, and Blueprint Controllers.
- Due-date reminders are generated when the notification inbox is opened. A production deployment requiring the SRS one-minute delivery window must schedule `python src/reminders.py` at least once per minute or run an equivalent worker.
- SMTP is optional and requires `SMTP_HOST` and `SMTP_FROM`; in-app notifications work without SMTP.
- SQLAlchemy `create_all()` does not migrate existing databases. Use migrations or a clean development database after model changes.
- This traceability table describes code paths; it is not a substitute for running the automated suite and measuring the NFR acceptance criteria.
