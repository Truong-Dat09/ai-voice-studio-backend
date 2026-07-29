from __future__ import annotations

from typing import Any

from fastapi import status


class AppException(Exception):
    def __init__(
        self,
        *,
        code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(message)

        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details or {}


class ValidationException(AppException):
    def __init__(
        self,
        message: str = "Dữ liệu không hợp lệ",
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            code="validation_error",
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            details=details,
        )


class AuthenticationException(AppException):
    def __init__(
        self,
        message: str = "Thông tin đăng nhập không hợp lệ",
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            code="authentication_failed",
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
            details=details,
        )


class AuthorizationException(AppException):
    def __init__(
        self,
        message: str = "Bạn không có quyền thực hiện thao tác này",
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            code="permission_denied",
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
            details=details,
        )


class ResourceNotFoundException(AppException):
    def __init__(
        self,
        resource_name: str,
        *,
        resource_id: str | int | None = None,
    ) -> None:
        details: dict[str, Any] = {
            "resource": resource_name,
        }

        if resource_id is not None:
            details["resource_id"] = str(resource_id)

        super().__init__(
            code="resource_not_found",
            message=f"Không tìm thấy {resource_name}",
            status_code=status.HTTP_404_NOT_FOUND,
            details=details,
        )


class ConflictException(AppException):
    def __init__(
        self,
        message: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            code="resource_conflict",
            message=message,
            status_code=status.HTTP_409_CONFLICT,
            details=details,
        )


class RateLimitException(AppException):
    def __init__(
        self,
        message: str = "Bạn đã gửi quá nhiều yêu cầu",
        *,
        retry_after_seconds: int | None = None,
    ) -> None:
        details: dict[str, Any] = {}

        if retry_after_seconds is not None:
            details["retry_after_seconds"] = retry_after_seconds

        super().__init__(
            code="rate_limit_exceeded",
            message=message,
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            details=details,
        )


class ServiceUnavailableException(AppException):
    def __init__(
        self,
        service_name: str,
        *,
        message: str | None = None,
    ) -> None:
        super().__init__(
            code="service_unavailable",
            message=message or f"Dịch vụ {service_name} hiện không khả dụng",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            details={
                "service": service_name,
            },
        )
