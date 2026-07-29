from __future__ import annotations

import shutil
import tarfile
import zipfile
from pathlib import Path

from app.model_manager.errors import ModelInstallationError
from app.model_manager.types import ModelArchiveType


def _safe_target(
    root: Path,
    member_name: str,
) -> Path:
    root_resolved = root.resolve()
    target = (root_resolved / member_name).resolve()

    try:
        target.relative_to(root_resolved)
    except ValueError as error:
        raise ModelInstallationError(
            f"Archive chứa đường dẫn không an toàn: {member_name}"
        ) from error

    return target


def install_artifact(
    source: Path,
    destination: Path,
    archive_type: ModelArchiveType,
) -> None:
    if not source.is_file():
        raise ModelInstallationError(f"Không tìm thấy artifact nguồn: {source}")

    destination.mkdir(
        parents=True,
        exist_ok=True,
    )

    if archive_type is ModelArchiveType.FILE:
        shutil.copy2(
            source,
            destination / source.name,
        )
        return

    if archive_type is ModelArchiveType.ZIP:
        with zipfile.ZipFile(source) as zip_archive:
            zip_members = zip_archive.infolist()

            for zip_member in zip_members:
                _safe_target(
                    destination,
                    zip_member.filename,
                )

            zip_archive.extractall(
                destination,
                members=zip_members,
            )
        return

    if archive_type is ModelArchiveType.TAR:
        with tarfile.open(source, mode="r:*") as tar_archive:
            tar_members = tar_archive.getmembers()

            for tar_member in tar_members:
                _safe_target(
                    destination,
                    tar_member.name,
                )

                if tar_member.issym() or tar_member.islnk():
                    raise ModelInstallationError(
                        f"Archive chứa liên kết không an toàn: {tar_member.name}"
                    )

            tar_archive.extractall(
                destination,
                members=tar_members,
            )
        return

    raise ModelInstallationError(f"Archive type không hỗ trợ: {archive_type.value}")
