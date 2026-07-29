from __future__ import annotations

import hashlib
import re
from pathlib import Path
from uuid import UUID

from app.storage.paths import StoragePaths

_SAFE_NAME = re.compile(r"[^A-Za-z0-9._-]+")


class DocumentStorage:
    def __init__(self, paths: StoragePaths) -> None:
        self._root = (paths.root / "documents").resolve()
        self._root.mkdir(parents=True, exist_ok=True)

    def save(self, *, user_id: UUID, document_id: UUID, filename: str, data: bytes) -> Path:
        user_directory = (self._root / str(user_id)).resolve()
        user_directory.mkdir(parents=True, exist_ok=True)
        safe_name = _SAFE_NAME.sub("_", Path(filename).name).strip("._") or "document.bin"
        path = (user_directory / f"{document_id}-{safe_name}").resolve()
        self._assert_inside(path)
        path.write_bytes(data)
        return path

    def delete(self, stored_path: str) -> bool:
        path = Path(stored_path).resolve()
        self._assert_inside(path)
        if not path.exists():
            return False
        path.unlink()
        return True

    @staticmethod
    def sha256(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    def _assert_inside(self, path: Path) -> None:
        if path != self._root and self._root not in path.parents:
            raise ValueError("Đường dẫn tài liệu nằm ngoài thư mục lưu trữ")
