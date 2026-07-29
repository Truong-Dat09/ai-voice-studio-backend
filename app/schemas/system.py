from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class ApiInfoResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    application: str
    version: str
    environment: str
    api_version: str = "v1"
    documentation_url: str | None
    openapi_url: str | None
