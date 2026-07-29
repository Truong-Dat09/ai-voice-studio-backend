from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.schemas.preset import PresetCreateRequest, PresetUpdateRequest


def test_preset_create_normalizes_name() -> None:
    payload = PresetCreateRequest(name="  Giọng   kể chuyện  ")
    assert payload.name == "Giọng kể chuyện"


def test_preset_update_requires_at_least_one_field() -> None:
    with pytest.raises(ValidationError):
        PresetUpdateRequest()


def test_preset_settings_validate_ranges() -> None:
    with pytest.raises(ValidationError):
        PresetCreateRequest(name="Nhanh", speed=2.1)
