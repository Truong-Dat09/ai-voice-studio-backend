from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from app.documents.chapters import ChapterDetector
from app.documents.errors import UnsupportedDocumentFormatError
from app.documents.readers import (
    DocumentReader,
    DocxReader,
    EpubReader,
    MarkdownReader,
    PdfDocumentReader,
    TextReader,
)
from app.documents.types import ParsedDocument


class DocumentParserRegistry:
    def __init__(
        self,
        readers: Sequence[DocumentReader],
        *,
        chapter_detector: ChapterDetector | None = None,
    ) -> None:
        self._readers = tuple(readers)
        self._chapter_detector = chapter_detector or ChapterDetector()

    @property
    def supported_extensions(self) -> tuple[str, ...]:
        extensions = {extension for reader in self._readers for extension in reader.extensions}
        return tuple(sorted(extensions))

    def parse(
        self,
        data: bytes,
        *,
        filename: str,
        media_type: str,
    ) -> ParsedDocument:
        extension = Path(filename).suffix.lower()

        for reader in self._readers:
            if not reader.supports(
                extension=extension,
                media_type=media_type,
            ):
                continue

            parsed = reader.parse(
                data,
                filename=filename,
                media_type=media_type,
            )

            chapters = tuple(
                self._chapter_detector.detect(
                    parsed.content,
                    fallback_title=parsed.title,
                )
            )

            return ParsedDocument(
                title=parsed.title,
                content=parsed.content,
                format=parsed.format,
                media_type=parsed.media_type,
                metadata=parsed.metadata,
                chapters=chapters,
            )

        identifier = extension or media_type
        raise UnsupportedDocumentFormatError(f"Định dạng tài liệu không được hỗ trợ: {identifier}")


def create_default_document_registry() -> DocumentParserRegistry:
    return DocumentParserRegistry(
        (
            TextReader(),
            MarkdownReader(),
            DocxReader(),
            PdfDocumentReader(),
            EpubReader(),
        )
    )
