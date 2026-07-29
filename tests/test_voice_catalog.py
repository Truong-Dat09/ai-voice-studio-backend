from __future__ import annotations

import pytest

from app.core.enums import VoiceProvider
from app.tts.voices import VoiceNotFoundError, create_default_voice_catalog


def test_voice_catalog_filters_provider_and_language() -> None:
    catalog = create_default_voice_catalog()

    voices = catalog.list(provider=VoiceProvider.DEVELOPMENT, language="vi-VN")

    assert len(voices) == 3
    assert all(voice.provider is VoiceProvider.DEVELOPMENT for voice in voices)


def test_voice_catalog_rejects_unknown_voice() -> None:
    catalog = create_default_voice_catalog()

    with pytest.raises(VoiceNotFoundError):
        catalog.get("missing")


def test_voice_catalog_validates_provider() -> None:
    catalog = create_default_voice_catalog()

    with pytest.raises(ValueError, match="không phải piper"):
        catalog.resolve(
            voice_id="default",
            provider=VoiceProvider.PIPER,
            language="vi",
        )
