# Security and Reliability NFR Verification

## Summary
- Verified in this environment: retry strategy logic and Singleton instance identity (via `unittest`).
- Pending / Needs full app & DB: SQLAlchemy repository/seed execution, password hashing in live registration, auth/membership checks (401/403), and SMTP delivery time.

## NFR-02: Reliability
- Requirement: Retry failed email notifications at least 3 times after the initial attempt.
- How tested: Unit tests in `tests/test_member2_units.py` (`test_retry_strategy_does_three_retries_after_initial` and `test_retry_strategy_succeeds_after_two_retries`).
- Actual result: Passed via `unittest` (3 retries after initial attempt = 4 total calls on permanent failure).
- Status: Verified (unit logic only). Live SMTP timing and retry logs still need manual verification.

## NFR-03: Security
- Requirement: Passwords must use salted hashes (never plain text), and protected routes must verify login and workspace membership.
- How tested: Static review of `src/seed.py` (uses `generate_password_hash`) and `src/repositories/user_repo.py` (no plain-text password field).
- Actual result: Not executed as a security test (no HTTP/auth routes or live DB in V4).
- Status: Pending / Needs manual verification after merging `src/app.py`, `src/extensions.py`, `src/models/*.py`, and route controllers.
