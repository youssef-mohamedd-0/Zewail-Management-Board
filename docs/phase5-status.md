# Phase 5 Submission Status and Evidence

## Main application selection

The root project (`src/`, `tests/`, `docs/`, `deployment/`) is the active Flask application. The nested `integrations/` directories are archived integration snapshots and contain duplicate/older source trees and test suites. Root pytest collection is now explicitly limited to `tests/` through `pytest.ini`.

## Fixes made in this pass

1. Removed the test-only `_FakeTask.column` relationship that declared `backref="tasks"` against `BoardColumn.tasks`. The stage-deletion tests now use the real `Task` model, retaining the production `Task.column` / `BoardColumn.tasks` `back_populates` mapping.
2. Changed `/` to redirect to `/workspaces/` as the app-factory contract expects. The workspace endpoint and all protected operations still enforce authentication and membership; this does not disable authentication.
3. Implemented checklist text editing, which was missing from the FR-16 workflow, and added positive/negative tests.
4. Added a specific `assigned` activity entry when task assignees change.
5. Restricted due-date reminders to tasks due today or tomorrow, rather than also generating reminders for overdue tasks.
6. Added pytest collection configuration to exclude archived integration snapshots.
7. Ensured the Docker image creates `/app/instance`, matching the documented SQLite volume path.

## Requirement coverage review

The root implementation includes account registration/login/logout and profile/password flows; system and workspace roles; workspace and membership management; boards and configurable stages; tasks, assignments, priority, due dates, movement, labels and search/filtering; checklists; comments; in-app notifications; activity history; and optional SMTP delivery. FR-16 now includes checklist text editing. FR-20 attachments remain excluded because the SRS itself marks them provisional and the Phase 3 design excludes them from version 1.0 pending scope confirmation.

## Automated test inventory

The root test suite contains 73 test functions after the checklist and mapper-regression tests were added. This count is a static inventory, not a passing test result. Test execution could not be performed in the supplied runtime because Flask, Flask-SQLAlchemy, Flask-Login and Flask-WTF are not installed, and package installation was blocked by unavailable network access. No pass/fail result is claimed. Run `pip install -r requirements.txt pytest-cov` followed by `PYTHONPATH=src pytest -q` in an environment with package access.

## NFR verification status

- **NFR-01 performance:** `tools/measure_performance.py` measures board and workspace route response times against the 2-second / 95% threshold. No empirical run was possible in this runtime; generate `docs/performance-results.json` using the documented command.
- **NFR-02 reliability:** the SMTP adapter retries failed sends up to three times; in-app notifications are persisted. Due-date reminders require a scheduler to run `python src/reminders.py` at least once per minute for the one-minute target. No delivery-rate or timing evidence is claimed.
- **NFR-03 security:** salted password hashing, workspace membership checks, role checks, CSRF protection and private notification ownership are implemented. Run the automated suite in a provisioned environment to verify the acceptance tests.
- **NFR-04 usability:** Bootstrap-based server-rendered pages and field validation are implemented. A viewport-based manual study and measured evidence remain outstanding.
- **NFR-05 maintainability:** SQLAlchemy models, Flask Blueprint controllers and Jinja templates are separated. Note the SRS contains Django MVT wording while the Phase 3 design and implementation specify Flask MVC; the code follows the Phase 3 Flask design. This discrepancy should be acknowledged in the submission.

## Build and CI

The root Dockerfile uses Python 3.12, installs application dependencies and Gunicorn, and launches the Flask app. `.github/workflows/ci.yml` runs the root test suite and builds the Docker image on pushes and pull requests. Docker is not installed in the supplied runtime, so an actual image build was not performed here. GitHub Actions must provide the final remote build evidence.
