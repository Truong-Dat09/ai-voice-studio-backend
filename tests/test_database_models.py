from __future__ import annotations

from app.db.base import Base
from app.db.model_registry import AuditLog, Job, RefreshToken, TTSPreset, User


def test_registered_database_tables() -> None:
    assert set(Base.metadata.tables) == {
        "api_keys",
        "audit_logs",
        "document_chapters",
        "documents",
        "engine_configs",
        "job_attempts",
        "job_voice_configurations",
        "jobs",
        "project_jobs",
        "pronunciation_dictionaries",
        "pronunciation_rules",
        "projects",
        "refresh_tokens",
        "tts_models",
        "tts_presets",
        "usage_records",
        "user_quotas",
        "users",
        "voice_studio_profiles",
        "project_folders",
        "project_revisions",
    }


def test_user_model_table_name() -> None:
    assert User.__tablename__ == "users"


def test_refresh_token_model_table_name() -> None:
    assert RefreshToken.__tablename__ == "refresh_tokens"


def test_audit_log_model_table_name() -> None:
    assert AuditLog.__tablename__ == "audit_logs"


def test_job_model_table_name() -> None:
    assert Job.__tablename__ == "jobs"


def test_user_unique_columns() -> None:
    user_table = Base.metadata.tables["users"]
    assert user_table.c.username.unique is True
    assert user_table.c.email.unique is True


def test_refresh_token_hash_is_unique() -> None:
    refresh_token_table = Base.metadata.tables["refresh_tokens"]
    assert refresh_token_table.c.token_hash.unique is True


def test_job_progress_constraint_exists() -> None:
    job_table = Base.metadata.tables["jobs"]
    constraint_names = {constraint.name for constraint in job_table.constraints}
    assert any(name and "progress_range" in name for name in constraint_names)


def test_tts_preset_model_table_name() -> None:
    assert TTSPreset.__tablename__ == "tts_presets"
