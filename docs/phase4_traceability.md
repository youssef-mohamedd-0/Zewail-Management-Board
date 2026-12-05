# Phase 4 Traceability Report

This report maps the collaboration work to the supplied SRS. Features marked implemented are in the current prototype copy and require integration with the team's authentication and task modules before final merge.

| Requirement / deliverable | Evidence in code | Status |
|---|---|---|
| FR-16 Checklists | `src/management_board/checklists.py`, `templates/checklists/task_checklist.html`, `ChecklistItem` model | Workspace members can add, edit, and complete/reopen checklist items on a task. |
| FR-17 Comments | `src/management_board/comments.py`, `templates/comments/task_comments.html`, `Comment` model | Add, list, edit, and delete comments; access is restricted to workspace members and edits/deletes to the comment author. |
| FR-18 Notifications | `models.py`, `services/collaboration.py`, `notifications.py`, `templates/notifications/inbox.html` | Comment notifications, inbox, selected-read action, and due reminder command are implemented. An assignment notification helper is ready for the task-assignment route to call. SMTP email sends only when SMTP environment settings are configured. |
| FR-19 Activity log | `ActivityLog` model, `services/collaboration.py`, `activity.py`, `templates/activity/workspace_activity.html` | Comment actions and task assignment are recorded; workspace members can view the latest 100 entries. Other task and membership operations must call `record_activity` when those modules are integrated. |
| FR-20 Attachments | Excluded by the design scope note | Not implemented; the SRS labels attachments provisional and the design excludes them from the initial release. |
| pytest setup | `pytest.ini`, `tests/conftest.py`, `tests/test_collaboration.py` | Test discovery, in-memory database fixture, and collaboration coverage are prepared. Tests have not been run. |
| Traceability report | `docs/phase4_traceability.md` | This report maps current evidence and remaining integration work. |

## Integration notes

- The routes temporarily use `demo@example.com` until the authentication feature is merged.
- The task-assignment helper and due-reminder CLI command should be called or scheduled by the integrated task/deployment modules.
- The copy uses a fresh SQLite database name so its added fields and tables do not alter the earlier demo database.
