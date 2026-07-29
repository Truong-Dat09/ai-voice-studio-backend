from __future__ import annotations

from unittest.mock import Mock

import pytest

from app.core.enums import UserRole
from app.core.exceptions import AuthorizationException
from app.dependencies.auth import require_admin
from app.models.user import User


def make_user(role: UserRole) -> User:
    user = Mock(spec=User)
    user.role = role
    return user


def test_require_admin_accepts_admin() -> None:
    user = make_user(UserRole.ADMIN)
    assert require_admin(user) is user


def test_require_admin_rejects_regular_user() -> None:
    with pytest.raises(AuthorizationException):
        require_admin(make_user(UserRole.USER))
