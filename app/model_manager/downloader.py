from __future__ import annotations

import asyncio
import shutil
from pathlib import Path
from urllib.parse import ParseResult, unquote, urlparse

import httpx

from app.model_manager.errors import ModelDownloadError


class ModelDownloader:
    def __init__(
        self,
        *,
        timeout_seconds: float = 300.0,
        chunk_size: int = 1024 * 1024,
    ) -> None:
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds phải lớn hơn 0")

        if chunk_size <= 0:
            raise ValueError("chunk_size phải lớn hơn 0")

        self._timeout = httpx.Timeout(timeout_seconds)
        self._chunk_size = chunk_size

    async def download(
        self,
        source: str,
        destination: Path,
    ) -> Path:
        normalized_source = source.strip()
        if not normalized_source:
            raise ModelDownloadError("Nguồn tải model không được để trống")

        destination = destination.expanduser().resolve()
        destination.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        if self._is_local_path(normalized_source):
            source_path = Path(normalized_source).expanduser().resolve()
            return await asyncio.to_thread(
                self._copy_local,
                source_path,
                destination,
            )

        parsed = urlparse(normalized_source)

        if parsed.scheme == "file":
            source_path = self._resolve_file_url(parsed)
            return await asyncio.to_thread(
                self._copy_local,
                source_path,
                destination,
            )

        if parsed.scheme not in {"http", "https"}:
            scheme = parsed.scheme or "<trống>"
            raise ModelDownloadError(f"Giao thức tải model không được hỗ trợ: {scheme}")

        return await self._download_http(
            normalized_source,
            destination,
        )

    @staticmethod
    def _is_local_path(source: str) -> bool:
        path = Path(source)

        if path.is_absolute():
            return True

        return (
            len(source) >= 3
            and source[0].isalpha()
            and source[1] == ":"
            and source[2] in {"\\", "/"}
        )

    @staticmethod
    def _resolve_file_url(
        parsed: ParseResult,
    ) -> Path:
        decoded_path = unquote(parsed.path)

        if parsed.netloc:
            return Path(f"//{parsed.netloc}{decoded_path}").expanduser().resolve()

        if len(decoded_path) >= 3 and decoded_path[0] == "/" and decoded_path[2] == ":":
            decoded_path = decoded_path[1:]

        return Path(decoded_path).expanduser().resolve()

    @staticmethod
    def _temporary_path(
        destination: Path,
    ) -> Path:
        return destination.with_name(f"{destination.name}.part")

    def _copy_local(
        self,
        source: Path,
        destination: Path,
    ) -> Path:
        if not source.is_file():
            raise ModelDownloadError(f"Không tìm thấy artifact nguồn: {source}")

        if source == destination:
            return destination

        temporary_path = self._temporary_path(destination)

        try:
            shutil.copyfile(
                source,
                temporary_path,
            )
            temporary_path.replace(destination)
        except OSError as error:
            temporary_path.unlink(missing_ok=True)
            raise ModelDownloadError(f"Sao chép model thất bại từ {source}: {error}") from error

        return destination

    async def _download_http(
        self,
        source: str,
        destination: Path,
    ) -> Path:
        temporary_path = self._temporary_path(destination)
        existing_size = temporary_path.stat().st_size if temporary_path.exists() else 0
        headers = {"Range": f"bytes={existing_size}-"} if existing_size > 0 else {}

        try:
            async with (
                httpx.AsyncClient(
                    timeout=self._timeout,
                    follow_redirects=True,
                ) as client,
                client.stream(
                    "GET",
                    source,
                    headers=headers,
                ) as response,
            ):
                if response.status_code == httpx.codes.REQUESTED_RANGE_NOT_SATISFIABLE:
                    return self._finalize_completed_partial(
                        temporary_path,
                        destination,
                    )

                response.raise_for_status()

                should_append = (
                    existing_size > 0 and response.status_code == httpx.codes.PARTIAL_CONTENT
                )
                file_mode = "ab" if should_append else "wb"

                with temporary_path.open(file_mode) as output_file:
                    async for chunk in response.aiter_bytes(self._chunk_size):
                        if chunk:
                            output_file.write(chunk)

        except (OSError, httpx.HTTPError) as error:
            raise ModelDownloadError(f"Tải model thất bại từ {source}: {error}") from error

        if not temporary_path.is_file():
            raise ModelDownloadError(f"Không tạo được file tải tạm cho model: {temporary_path}")

        temporary_path.replace(destination)
        return destination

    @staticmethod
    def _finalize_completed_partial(
        temporary_path: Path,
        destination: Path,
    ) -> Path:
        if not temporary_path.is_file():
            raise ModelDownloadError("Máy chủ trả về HTTP 416 nhưng không tồn tại file tải tạm")

        temporary_path.replace(destination)
        return destination
