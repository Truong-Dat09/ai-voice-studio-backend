from __future__ import annotations

from enum import Enum


class StringEnum(str, Enum):
    def __str__(self) -> str:
        return str(self.value)


class AppEnvironment(StringEnum):
    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


class UserRole(StringEnum):
    ADMIN = "admin"
    USER = "user"


class UserStatus(StringEnum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    LOCKED = "locked"
    PENDING = "pending"


class JobStatus(StringEnum):
    QUEUED = "queued"
    PROCESSING = "processing"
    MERGING = "merging"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class TTSStage(StringEnum):
    QUEUED = "queued"
    PREPARING = "preparing"
    PREPROCESSING = "preprocessing"
    CHUNKING = "chunking"
    SYNTHESIZING = "synthesizing"
    POSTPROCESSING = "postprocessing"
    SAVING = "saving"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class OutputFormat(StringEnum):
    MP3 = "mp3"
    WAV = "wav"


class VoiceGender(StringEnum):
    MALE = "male"
    FEMALE = "female"
    NEUTRAL = "neutral"


class VoiceTone(StringEnum):
    HIGH = "high"
    DEEP = "deep"
    WARM = "warm"
    CUTE = "cute"
    POWERFUL = "powerful"
    NARRATIVE = "narrative"


class VoiceProvider(StringEnum):
    DEVELOPMENT = "development"
    ELEVENLABS = "elevenlabs"
    PIPER = "piper"
    KOKORO = "kokoro"
    CHATTERBOX = "chatterbox"


class SpeakingStyle(StringEnum):
    NEUTRAL = "neutral"
    NARRATION = "narration"
    CONVERSATION = "conversation"
    NEWS = "news"
    PODCAST = "podcast"
    AUDIOBOOK = "audiobook"
    ADVERTISEMENT = "advertisement"


class VoiceEmotion(StringEnum):
    NEUTRAL = "neutral"
    HAPPY = "happy"
    SAD = "sad"
    ANGRY = "angry"
    EXCITED = "excited"
    CALM = "calm"
    SERIOUS = "serious"


class PronunciationMatchType(StringEnum):
    LITERAL = "literal"
    WHOLE_WORD = "whole_word"
    REGEX = "regex"


class AuditAction(StringEnum):
    LOGIN = "login"
    LOGOUT = "logout"
    REGISTER = "register"
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    DOWNLOAD = "download"
    GENERATE_AUDIO = "generate_audio"
    CANCEL_JOB = "cancel_job"
    RETRY_JOB = "retry_job"


class ModelStatus(StringEnum):
    REGISTERED = "registered"
    DOWNLOADING = "downloading"
    INSTALLED = "installed"
    INVALID = "invalid"
    DISABLED = "disabled"


class EngineHealth(StringEnum):
    UNKNOWN = "unknown"
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNAVAILABLE = "unavailable"


class UsageType(StringEnum):
    JOB_CREATED = "job_created"
    AUDIO_GENERATED = "audio_generated"
    ARTIFACT_DELETED = "artifact_deleted"


class ErrorCategory(StringEnum):
    VALIDATION = "validation"
    TIMEOUT = "timeout"
    ENGINE_UNAVAILABLE = "engine_unavailable"
    STORAGE = "storage"
    CANCELLED = "cancelled"
    INTERNAL = "internal"
