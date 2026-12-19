# Zewail Management Board

A Flask-based Kanban workspace for project teams. The application uses a modular MVC structure with Flask Blueprints, SQLAlchemy models, and Jinja templates.

## Features
- Account registration, login/logout, profile editing and password changes.
- Workspace creation, editing, deletion, membership management and workspace roles.
- Board management and configurable Kanban stages.
- Task creation, editing, deletion, multi-member assignment, priority, due dates, labels, search and filters.
- Task status movement, checklists, comments, in-app notifications, due-date reminders and workspace activity history.
- Server-side membership/role checks and password hashing.

Task file attachments are intentionally not included in version 1.0 because the SRS marks FR-20 provisional and the Phase 3 design excludes attachments pending scope confirmation.

## Requirements
- Python 3.11+
- Dependencies in `requirements.txt`
- SQLite for local development; PostgreSQL can be configured with `DATABASE_URL` for deployment.

## Local setup
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env  # Windows; use cp on Linux/macOS
python src/run.py
```
Open `http://127.0.0.1:5000`, register an account, then create a workspace and board.

## Tests
```bash
PYTHONPATH=src pytest -q
```

Pytest is configured to collect only the active root suite in `tests/`; archived integration snapshots are not part of the test run.

## Documentation
- [User manual](docs/user-manual.md)
- [Technical documentation](docs/technical-documentation.md)
- [Database schema](docs/database-schema.md)
- [SRS feature traceability](docs/feature-traceability.md)
- [NFR verification plan](docs/nfr-verification.md)
- [Phase 5 final report (PDF)](docs/phase5-final-report.pdf)

## Optional development seed data
Set `SEED_PASSWORD` to a password of at least eight characters, then run `python src/seed.py` against a disposable development database. The script is additive and does not delete existing data.

## Docker
```bash
docker build -t zewail-management-board .
docker run --rm -p 8000:8000 -e SECRET_KEY="replace-with-a-long-random-secret" -e DATABASE_URL="sqlite:////app/instance/zewail.db" zewail-management-board
```

## Repository structure
- `src/models`: persistent domain models (Model)
- `src/controllers`: request handling and authorization (Controller)
- `src/templates`: server-rendered pages (View)
- `tests`: automated tests
- `docs`: technical and verification documentation
- `deployment`: deployment notes and environment templates

## Important deployment note
`db.create_all()` creates missing tables but does not migrate an existing schema. Back up data and use a migration tool or recreate the development database after model changes. Never use `seed.py` against a database containing real data.
