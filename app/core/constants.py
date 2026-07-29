from __future__ import annotations

from typing import Final

API_V1_PREFIX: Final[str] = "/api/v1"

DEFAULT_PAGE_NUMBER: Final[int] = 1
DEFAULT_PAGE_SIZE: Final[int] = 20
MAX_PAGE_SIZE: Final[int] = 100

MIN_PASSWORD_LENGTH: Final[int] = 10
MAX_PASSWORD_LENGTH: Final[int] = 128

MIN_USERNAME_LENGTH: Final[int] = 3
MAX_USERNAME_LENGTH: Final[int] = 50

MAX_EMAIL_LENGTH: Final[int] = 254
MAX_DISPLAY_NAME_LENGTH: Final[int] = 100

MAX_PROJECT_NAME_LENGTH: Final[int] = 150
MAX_JOB_TITLE_LENGTH: Final[int] = 200

MAX_TTS_TEXT_LENGTH_PER_REQUEST: Final[int] = 2_000_000
DEFAULT_TTS_CHUNK_SIZE: Final[int] = 4_000
MAX_TTS_CHUNK_SIZE: Final[int] = 10_000

ACCESS_TOKEN_TYPE: Final[str] = "access"
REFRESH_TOKEN_TYPE: Final[str] = "refresh"

AUTHORIZATION_HEADER: Final[str] = "Authorization"
BEARER_PREFIX: Final[str] = "Bearer"

REQUEST_ID_HEADER: Final[str] = "X-Request-ID"
USER_AGENT_HEADER: Final[str] = "User-Agent"

UTC_TIMEZONE_NAME: Final[str] = "UTC"

SUPPORTED_AUDIO_EXTENSIONS: Final[frozenset[str]] = frozenset(
    {
        ".mp3",
        ".wav",
        ".ogg",
        ".m4a",
    }
)

SUPPORTED_TEXT_EXTENSIONS: Final[frozenset[str]] = frozenset(
    {
        ".txt",
        ".docx",
        ".pdf",
    }
)
