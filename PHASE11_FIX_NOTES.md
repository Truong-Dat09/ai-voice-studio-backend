# Phase 11 validation fix

This release candidate fixes the Windows validation failures reported after the initial Phase 11 package.

## Fixed

- Split the Phase 11 job constraint to satisfy Ruff E501.
- Isolated the SQLite test database by removing the previous test-only database before application imports.
  This ensures SQLAlchemy creates the current Phase 11 schema instead of reusing a stale pre-migration schema.
- Preserved backward compatibility in startup recovery for legacy recoverable-job test doubles that do not expose
  `priority` or `scheduled_for`.

## Required local database migration

Existing development and production databases must still be migrated explicitly:

```powershell
python -m alembic upgrade head
```

The test database reset is restricted to `tests/.test_runtime/database.db` and does not touch application data.
