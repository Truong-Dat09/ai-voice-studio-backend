from __future__ import annotations

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Enum,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import EngineHealth, VoiceProvider
from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class EngineConfig(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "engine_configs"
    __table_args__ = (
        UniqueConstraint("provider", name="uq_engine_configs_provider"),
        CheckConstraint("max_text_length >= 1", name="ck_engine_configs_text_length"),
        CheckConstraint("timeout_seconds >= 1", name="ck_engine_configs_timeout"),
        CheckConstraint("max_retries >= 0 AND max_retries <= 10", name="ck_engine_configs_retries"),
    )

    provider: Mapped[VoiceProvider] = mapped_column(
        Enum(VoiceProvider, name="engine_config_provider", native_enum=False),
        nullable=False,
    )
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    health: Mapped[EngineHealth] = mapped_column(
        Enum(EngineHealth, name="engine_health", native_enum=False),
        nullable=False,
        default=EngineHealth.UNKNOWN,
    )
    max_text_length: Mapped[int] = mapped_column(Integer, nullable=False, default=100000)
    timeout_seconds: Mapped[int] = mapped_column(Integer, nullable=False, default=900)
    max_retries: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    supported_speed_min: Mapped[float] = mapped_column(nullable=False, default=0.5)
    supported_speed_max: Mapped[float] = mapped_column(nullable=False, default=2.0)
    settings_json: Mapped[dict[str, object]] = mapped_column(JSON, nullable=False, default=dict)
    last_error: Mapped[str | None] = mapped_column(String(1000))
