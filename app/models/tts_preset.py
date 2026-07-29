from __future__ import annotations

from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import OutputFormat, VoiceProvider
from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class TTSPreset(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "tts_presets"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_tts_presets_user_name"),
        CheckConstraint("speed >= 0.5 AND speed <= 2.0", name="ck_tts_presets_speed_range"),
        CheckConstraint("volume >= 0.0 AND volume <= 2.0", name="ck_tts_presets_volume_range"),
        CheckConstraint(
            "sample_rate >= 8000 AND sample_rate <= 96000",
            name="ck_tts_presets_sample_rate",
        ),
        Index("ix_tts_presets_user_default", "user_id", "is_default"),
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))
    voice: Mapped[str] = mapped_column(String(120), nullable=False, default="default")
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="vi")
    engine: Mapped[VoiceProvider] = mapped_column(
        Enum(VoiceProvider, name="preset_voice_provider", native_enum=False),
        nullable=False,
        default=VoiceProvider.DEVELOPMENT,
    )
    output_format: Mapped[OutputFormat] = mapped_column(
        Enum(OutputFormat, name="preset_output_format", native_enum=False),
        nullable=False,
        default=OutputFormat.WAV,
    )
    speed: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    volume: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    sample_rate: Mapped[int] = mapped_column(Integer, nullable=False, default=24000)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
