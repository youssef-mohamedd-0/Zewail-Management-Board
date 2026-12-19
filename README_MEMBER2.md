# Member 2 Deliverables (Phase 5 + Bonus 1C/1D)

## Run Unit Tests
```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Notes
- Uses `BoardColumn` (never `Stage`).
- Does not create a separate `SQLAlchemy()` instance or `config.py`.
- Keep work on a dedicated branch (e.g., `bonus/repository-pattern`) and do not delete branches after merging.
