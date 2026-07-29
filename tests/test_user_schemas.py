from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.enums import UserStatus
from app.schemas.user import AdminUpdateUserRequest, ChangePasswordRequest, UpdateProfileRequest


def test_update_profile_strips_display_name() -> None:
    payload = UpdateProfileRequest(display_name="  Trương Đạt  ")
    assert payload.display_name == "Trương Đạt"


def test_change_password_rejects_same_password() -> None:
    with pytest.raises(ValidationError):
        ChangePasswordRequest(
            current_password="StrongPassword123!",
            new_password="StrongPassword123!",
        )


def test_admin_update_requires_at_least_one_field() -> None:
    with pytest.raises(ValidationError):
        AdminUpdateUserRequest()


def test_admin_update_accepts_status() -> None:
    payload = AdminUpdateUserRequest(status=UserStatus.LOCKED)
    assert payload.status == UserStatus.LOCKED
