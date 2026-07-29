from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import JobStatus, OutputFormat, TTSStage, VoiceProvider
from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Job(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "jobs"
    __table_args__ = (
        CheckConstraint("progress >= 0 AND progress <= 100", name="ck_jobs_progress_range"),
        CheckConstraint("speed >= 0.5 AND speed <= 2.0", name="ck_jobs_speed_range"),
        CheckConstraint("volume >= 0.0 AND volume <= 2.0", name="ck_jobs_volume_range"),
        CheckConstraint("sample_rate >= 8000 AND sample_rate <= 96000", name="ck_jobs_sample_rate"),
        CheckConstraint("priority >= 0 AND priority <= 100", name="ck_jobs_priority_range"),
        CheckConstraint(
            "max_attempts >= 1 AND max_attempts <= 11",
            name="ck_jobs_max_attempts_range",
        ),
        Index("ix_jobs_user_status_created", "user_id", "status", "created_at"),
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    title: Mapped[str] = mapped_column(String(160), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    voice: Mapped[str] = mapped_column(String(120), nullable=False, default="default")
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="vi")
    engine: Mapped[VoiceProvider] = mapped_column(
        Enum(VoiceProvider, name="voice_provider", native_enum=False, validate_strings=True),
        nullable=False,
        default=VoiceProvider.DEVELOPMENT,
    )
    output_format: Mapped[OutputFormat] = mapped_column(
        Enum(OutputFormat, name="output_format", native_enum=False, validate_strings=True),
        nullable=False,
        default=OutputFormat.WAV,
    )
    speed: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    volume: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    sample_rate: Mapped[int] = mapped_column(Integer, nullable=False, default=24000)
    estimated_duration_seconds: Mapped[float | None] = mapped_column(Float)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=50, index=True)
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), index=True)
    max_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=3)
    current_stage: Mapped[TTSStage] = mapped_column(
        Enum(TTSStage, name="tts_stage", native_enum=False, validate_strings=True),
        nullable=False,
        default=TTSStage.QUEUED,
    )
    status: Mapped[JobStatus] = mapped_column(
        Enum(JobStatus, name="job_status", native_enum=False, validate_strings=True),
        nullable=False,
        default=JobStatus.QUEUED,
        index=True,
    )
    progress: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    cancel_requested: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    output_file_path: Mapped[str | None] = mapped_column(String(1024))
    error_message: Mapped[str | None] = mapped_column(Text)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
