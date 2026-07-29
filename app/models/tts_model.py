from __future__ import annotations

from sqlalchemy import BigInteger, Boolean, Enum, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import ModelStatus, VoiceProvider
from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class TTSModel(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "tts_models"
    __table_args__ = (
        UniqueConstraint("provider", "model_key", name="uq_tts_models_provider_key"),
        Index("ix_tts_models_provider_status", "provider", "status"),
    )

    provider: Mapped[VoiceProvider] = mapped_column(
        Enum(VoiceProvider, name="model_voice_provider", native_enum=False),
        nullable=False,
    )
    model_key: Mapped[str] = mapped_column(String(120), nullable=False)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    version: Mapped[str] = mapped_column(String(64), nullable=False, default="1.0")
    description: Mapped[str | None] = mapped_column(String(1000))
    local_path: Mapped[str | None] = mapped_column(String(1024))
    checksum_sha256: Mapped[str | None] = mapped_column(String(64))
    size_bytes: Mapped[int | None] = mapped_column(BigInteger)
    languages_csv: Mapped[str] = mapped_column(String(500), nullable=False, default="vi,en")
    status: Mapped[ModelStatus] = mapped_column(
        Enum(ModelStatus, name="tts_model_status", native_enum=False),
        nullable=False,
        default=ModelStatus.REGISTERED,
    )
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
