from __future__ import annotations

import os
from pathlib import Path

_TEST_ROOT = Path(__file__).resolve().parent / ".test_runtime"
_TEST_ROOT.mkdir(parents=True, exist_ok=True)

os.environ.setdefault("APP_ENV", "testing")
os.environ.setdefault("APP_DEBUG", "false")
os.environ.setdefault("SECRET_KEY", "test-secret-key-that-is-at-least-32-characters-long")
os.environ.setdefault(
    "DATABASE_URL",
    f"sqlite+aiosqlite:///{(_TEST_ROOT / 'database.db').as_posix()}",
)
os.environ.setdefault("STORAGE_ROOT", str(_TEST_ROOT / "storage"))
