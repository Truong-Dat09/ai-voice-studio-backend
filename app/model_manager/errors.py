from __future__ import annotations

from fastapi import status

from app.core.exceptions import AppException


class ModelManagerError(AppException):
    def __init__(
        self,
        message: str,
        *,
        code: str = "model_manager_error",
        status_code: int = status.HTTP_400_BAD_REQUEST,
    ) -> None:
        super().__init__(code=code, message=message, status_code=status_code)


class ModelManifestError(ModelManagerError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="model_manifest_error")


class ModelDownloadError(ModelManagerError):
    def __init__(self, message: str) -> None:
        super().__init__(
            message,
            code="model_download_error",
            status_code=status.HTTP_502_BAD_GATEWAY,
        )


class ModelChecksumError(ModelManagerError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="model_checksum_error")


class ModelInstallationError(ModelManagerError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="model_installation_error")
