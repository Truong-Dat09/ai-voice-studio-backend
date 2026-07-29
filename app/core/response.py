from __future__ import annotations

from datetime import datetime
from typing import Any, Generic, TypeVar

from pydantic import BaseModel, ConfigDict, Field

from app.core.timezone import utc_now

T = TypeVar("T")


class ResponseMeta(BaseModel):
    model_config = ConfigDict(frozen=True)

    request_id: str | None = None
    timestamp: datetime = Field(default_factory=utc_now)


class ApiResponse(BaseModel, Generic[T]):
    model_config = ConfigDict(frozen=True)

    success: bool = True
    data: T
    meta: ResponseMeta = Field(default_factory=ResponseMeta)


class ErrorDetail(BaseModel):
    model_config = ConfigDict(frozen=True)

    code: str
    message: str
    details: dict[str, Any] = Field(default_factory=dict)


class ErrorResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    success: bool = False
    error: ErrorDetail
    meta: ResponseMeta = Field(default_factory=ResponseMeta)


def create_success_response(
    data: T,
    *,
    request_id: str | None = None,
) -> ApiResponse[T]:
    return ApiResponse[T](
        data=data,
        meta=ResponseMeta(request_id=request_id),
    )


def create_error_response(
    *,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
    request_id: str | None = None,
) -> ErrorResponse:
    return ErrorResponse(
        error=ErrorDetail(
            code=code,
            message=message,
            details=details or {},
        ),
        meta=ResponseMeta(request_id=request_id),
    )
