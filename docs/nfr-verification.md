# Non-Functional Requirement Verification Plan

The SRS defines five measurable NFRs. The following commands and checks provide a repeatable verification path. Results must be generated on the team's actual environment before claiming compliance.

| NFR | SRS acceptance criterion | Verification procedure | Current evidence in this archive |
|---|---|---|---|
| NFR-01 Performance | At least 95% of board loads complete within 2 seconds | Run `python tools/measure_performance.py --samples 30 --output docs/performance-results.json`; inspect p95 and count within 2000 ms | Measurement script added; no result is claimed because dependencies could not be installed in this environment |
| NFR-02 Reliability | At least 99% of notifications arrive within 60 seconds; failed email attempts retried at least three times | Generate assignment/comment/due-date events, compare creation and delivery timestamps, and test SMTP failure/recovery using a controlled SMTP test server | In-app notifications are persisted; SMTP adapter performs up to three attempts. Due reminders require `python src/reminders.py` to be scheduled at least once per minute for the one-minute target. End-to-end delivery measurement remains to be run |
| NFR-03 Security | Non-members denied; no plaintext passwords stored | Run access-control tests for anonymous/non-member/viewer accounts; inspect `password_hash` values and test password verification | Werkzeug salted password hashing and server-side membership checks implemented; tests added/existing tests cover access restrictions |
| NFR-04 Usability | Core controls visible/operable on desktop and mobile without horizontal page overflow; clear field-level validation | Test at desktop and mobile viewport sizes; complete registration, board viewing, task update and notification workflows; record issues | Bootstrap responsive layout and WTForms validation implemented; manual viewport study remains to be performed |
| NFR-05 Maintainability | MVC responsibilities identifiable; a contained change can be tested without unrelated layer coupling | Trace routes through Blueprint controllers, SQLAlchemy models and Jinja templates; run the full suite after an isolated change | Flask Blueprints, model modules and template views are separated; test run remains pending |

## Test execution

```bash
pip install -r requirements.txt pytest-cov
PYTHONPATH=src pytest -q --cov=src/controllers --cov=src/models --cov-report=term-missing
```

The course Phase 5 baseline requires at least 12 automated tests, a Dockerfile, and a GitHub Actions workflow that runs tests and builds the Docker image. This repository currently contains more than 12 test functions, a root Dockerfile and `.github/workflows/ci.yml`. The pipeline must still be run on GitHub to establish a passing build. In the supplied runtime, pytest could not start because Flask dependencies were absent and package installation was blocked; no passing test count is claimed.

## Scope note

FR-20 task attachments remain excluded from version 1.0 because the SRS labels them provisional and the Phase 3 design explicitly excludes them pending scope confirmation.
