import pytest
from pydantic import ValidationError

from app.schemas.project import ProjectCreateRequest, ProjectUpdateRequest


def test_project_name_is_normalized() -> None:
    payload = ProjectCreateRequest(name="  Truyện   dài  ")
    assert payload.name == "Truyện dài"


def test_project_name_rejects_whitespace() -> None:
    with pytest.raises(ValidationError):
        ProjectCreateRequest(name="   ")


def test_project_update_supports_archive() -> None:
    payload = ProjectUpdateRequest(is_archived=True)
    assert payload.is_archived is True
