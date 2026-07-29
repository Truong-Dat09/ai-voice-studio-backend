from __future__ import annotations

from uuid import UUID

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Enum,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.core.enums import (
    OutputFormat,
    PronunciationMatchType,
    SpeakingStyle,
    VoiceEmotion,
    VoiceProvider,
)
from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class PronunciationDictionary(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "pronunciation_dictionaries"
    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "name",
            name="uq_pronunciation_dictionaries_user_name",
        ),
        Index("ix_pronunciation_dictionaries_user_default", "user_id", "is_default"),
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="vi")
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class PronunciationRule(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "pronunciation_rules"
    __table_args__ = (
        UniqueConstraint(
            "dictionary_id",
            "source",
            "match_type",
            "case_sensitive",
            name="uq_pronunciation_rules_identity",
        ),
        CheckConstraint("priority >= 0 AND priority <= 1000", name="ck_rules_priority"),
        Index("ix_pronunciation_rules_dictionary_priority", "dictionary_id", "priority"),
    )

    dictionary_id: Mapped[UUID] = mapped_column(
        ForeignKey("pronunciation_dictionaries.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source: Mapped[str] = mapped_column(String(240), nullable=False)
    replacement: Mapped[str] = mapped_column(String(500), nullable=False)
    match_type: Mapped[PronunciationMatchType] = mapped_column(
        Enum(
            PronunciationMatchType,
            name="pronunciation_match_type",
            native_enum=False,
        ),
        nullable=False,
        default=PronunciationMatchType.WHOLE_WORD,
    )
    case_sensitive: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class VoiceStudioProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "voice_studio_profiles"
    __table_args__ = (
        UniqueConstraint("user_id", "name", name="uq_voice_profiles_user_name"),
        CheckConstraint("speed >= 0.5 AND speed <= 2.0", name="ck_voice_profiles_speed"),
        CheckConstraint("volume >= 0.0 AND volume <= 2.0", name="ck_voice_profiles_volume"),
        CheckConstraint("pitch >= -12.0 AND pitch <= 12.0", name="ck_voice_profiles_pitch"),
        CheckConstraint(
            "stability >= 0.0 AND stability <= 1.0",
            name="ck_voice_profiles_stability",
        ),
        CheckConstraint(
            "similarity_boost >= 0.0 AND similarity_boost <= 1.0",
            name="ck_voice_profiles_similarity",
        ),
        CheckConstraint(
            "style_intensity >= 0.0 AND style_intensity <= 1.0",
            name="ck_voice_profiles_style_intensity",
        ),
        CheckConstraint("pause_short_ms >= 0", name="ck_voice_profiles_pause_short"),
        CheckConstraint("pause_sentence_ms >= 0", name="ck_voice_profiles_pause_sentence"),
        CheckConstraint("pause_long_ms >= 0", name="ck_voice_profiles_pause_long"),
        Index("ix_voice_profiles_user_default", "user_id", "is_default"),
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    pronunciation_dictionary_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("pronunciation_dictionaries.id", ondelete="SET NULL"),
        index=True,
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))
    voice: Mapped[str] = mapped_column(String(120), nullable=False, default="default")
    language: Mapped[str] = mapped_column(String(16), nullable=False, default="vi")
    engine: Mapped[VoiceProvider] = mapped_column(
        Enum(VoiceProvider, name="studio_voice_provider", native_enum=False),
        nullable=False,
        default=VoiceProvider.DEVELOPMENT,
    )
    output_format: Mapped[OutputFormat] = mapped_column(
        Enum(OutputFormat, name="studio_output_format", native_enum=False),
        nullable=False,
        default=OutputFormat.WAV,
    )
    speaking_style: Mapped[SpeakingStyle] = mapped_column(
        Enum(SpeakingStyle, name="speaking_style", native_enum=False),
        nullable=False,
        default=SpeakingStyle.NEUTRAL,
    )
    emotion: Mapped[VoiceEmotion] = mapped_column(
        Enum(VoiceEmotion, name="voice_emotion", native_enum=False),
        nullable=False,
        default=VoiceEmotion.NEUTRAL,
    )
    speed: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    volume: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    pitch: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    stability: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    similarity_boost: Mapped[float] = mapped_column(Float, nullable=False, default=0.75)
    style_intensity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    use_speaker_boost: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    sample_rate: Mapped[int] = mapped_column(Integer, nullable=False, default=24000)
    pause_short_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=150)
    pause_sentence_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=420)
    pause_long_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=700)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class JobVoiceConfiguration(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "job_voice_configurations"
    __table_args__ = (
        UniqueConstraint("job_id", name="uq_job_voice_configurations_job"),
        CheckConstraint("pitch >= -12.0 AND pitch <= 12.0", name="ck_job_voice_pitch"),
    )

    job_id: Mapped[UUID] = mapped_column(
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    profile_id: Mapped[UUID | None] = mapped_column(
        ForeignKey("voice_studio_profiles.id", ondelete="SET NULL"),
        index=True,
    )
    speaking_style: Mapped[SpeakingStyle] = mapped_column(
        Enum(SpeakingStyle, name="job_speaking_style", native_enum=False),
        nullable=False,
        default=SpeakingStyle.NEUTRAL,
    )
    emotion: Mapped[VoiceEmotion] = mapped_column(
        Enum(VoiceEmotion, name="job_voice_emotion", native_enum=False),
        nullable=False,
        default=VoiceEmotion.NEUTRAL,
    )
    pitch: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    stability: Mapped[float] = mapped_column(Float, nullable=False, default=0.5)
    similarity_boost: Mapped[float] = mapped_column(Float, nullable=False, default=0.75)
    style_intensity: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    use_speaker_boost: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    pause_short_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=150)
    pause_sentence_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=420)
    pause_long_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=700)
    pronunciation_rules: Mapped[list[dict[str, object]]] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )
    source_profile_snapshot: Mapped[str | None] = mapped_column(Text)
