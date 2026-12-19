# Testing and verification report

## Scope

Phase 5 unit tests, Flask integration tests, Docker build definition, GitHub Actions workflow, and performance and usability verification. Coverage is included for Bonus 3.

## Recorded local results

On Windows 11 with Python 3.13.5 and pytest 8.4.2, all **11 tests passed** in 3.10 seconds. The suite includes 3 isolated unit tests and 8 Flask integration and form checks. `pytest-cov` reported **76% line coverage** across `src` (423 of 557 statements). See `test-results.xml` and `coverage.xml` for the machine readable results.

Docker was unavailable in the local environment. The Dockerfile and the GitHub Actions build step are included. The Docker build and GitHub-hosted run remain to be verified when the workflow runs on GitHub.

## Test design

| Area | Expected result | Evidence |
|---|---|---|
| Activity unit test | A log is added once with the expected fields | `tests/test_units.py` |
| Notification unit test | The actor is skipped | `tests/test_units.py` |
| Assignment unit test | Duplicate assignment causes no notification or log | `tests/test_units.py` |
| Collaboration integration | Comments, checklists and reminder command persist expected changes | `tests/test_collaboration.py` |
| Page integration | Pages render, notifications can be marked read, and task creation and assignment are logged | `tests/test_integration_pages.py` |
| Basic form usability | Checklist and comment forms have associated labels and submit buttons | `tests/test_integration_pages.py` |

## Performance

The reproducible measurement uses Flask's test client, in-memory SQLite, three warmups and 30 timed requests per route. It measures application response time without a network. Results are in `performance-results.json`. These are local baseline measurements. The supplied task did not include a numeric NFR acceptance threshold, so compliance with an SRS limit remains to be assessed against the team's SRS.

| Route | Median (ms) | 95th percentile (ms) |
|---|---:|---:|
| `/` | 1.47 | 4.04 |
| `/workspaces/1` | 4.53 | 12.70 |
| `/tasks/1/checklist` | 2.61 | 4.02 |
| `/tasks/1/comments` | 2.85 | 3.92 |
| `/notifications` | 3.03 | 8.62 |

## Usability study

Automated form checks confirm basic labels and submission controls. A human usability study is still needed to assess ease of use. Ask participants to add and complete a checklist item, add a comment, and mark a notification as read. Record each task's completion, elapsed time, errors and a 1–5 ease rating. Compare results with the team's SRS criteria and record the participant count and date. No participant results are claimed here.

## References

- GitHub Actions Python guide: https://docs.github.com/en/actions/tutorials/build-and-test-code/python
- Docker build overview: https://docs.docker.com/build/concepts/overview/
