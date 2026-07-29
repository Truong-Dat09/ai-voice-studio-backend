from __future__ import annotations

import html
import io
import re
import zipfile
from abc import ABC, abstractmethod
from pathlib import PurePosixPath
from typing import ClassVar
from xml.etree import ElementTree

from docx import Document as DocxDocument
from pypdf import PdfReader

from app.documents.errors import DocumentParseError
from app.documents.normalizer import normalize_document_text
from app.documents.types import ParsedDocument

_TAG_RE = re.compile(r"<[^>]+>")
_MARKDOWN_RE = re.compile(r"(?m)^(?:#{1,6}\s+|>\s?|[-*+]\s+|\d+[.)]\s+)")
_INLINE_MARKDOWN_RE = re.compile(r"[`*_~]+")
_DOCX_MEDIA_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class DocumentReader(ABC):
    extensions: ClassVar[frozenset[str]]
    media_types: ClassVar[frozenset[str]]

    def supports(self, *, extension: str, media_type: str) -> bool:
        return extension.lower() in self.extensions or media_type.lower() in self.media_types

    @abstractmethod
    def parse(
        self,
        data: bytes,
        *,
        filename: str,
        media_type: str,
    ) -> ParsedDocument:
        raise NotImplementedError


class TextReader(DocumentReader):
    extensions = frozenset({".txt"})
    media_types = frozenset({"text/plain"})

    def parse(
        self,
        data: bytes,
        *,
        filename: str,
        media_type: str,
    ) -> ParsedDocument:
        text = _decode_text(data)
        return ParsedDocument(
            _stem(filename),
            normalize_document_text(text),
            "txt",
            "text/plain",
        )


class MarkdownReader(DocumentReader):
    extensions = frozenset({".md", ".markdown"})
    media_types = frozenset({"text/markdown", "text/x-markdown"})

    def parse(
        self,
        data: bytes,
        *,
        filename: str,
        media_type: str,
    ) -> ParsedDocument:
        raw = _decode_text(data)
        title = _stem(filename)
        for line in raw.splitlines():
            if line.startswith("# "):
                title = line[2:].strip() or title
                break
        text = _MARKDOWN_RE.sub("", raw)
        text = _INLINE_MARKDOWN_RE.sub("", text)
        return ParsedDocument(
            title,
            normalize_document_text(text),
            "markdown",
            "text/markdown",
        )


class DocxReader(DocumentReader):
    extensions = frozenset({".docx"})
    media_types = frozenset({_DOCX_MEDIA_TYPE})

    def parse(
        self,
        data: bytes,
        *,
        filename: str,
        media_type: str,
    ) -> ParsedDocument:
        try:
            document = DocxDocument(io.BytesIO(data))
        except Exception as exc:
            raise DocumentParseError("Tệp DOCX không hợp lệ hoặc đã bị hỏng") from exc
        paragraphs = [
            paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()
        ]
        text = normalize_document_text("\n\n".join(paragraphs))
        metadata = {
            "author": document.core_properties.author or None,
            "subject": document.core_properties.subject or None,
            "keywords": document.core_properties.keywords or None,
        }
        return ParsedDocument(
            document.core_properties.title or _stem(filename),
            text,
            "docx",
            _DOCX_MEDIA_TYPE,
            metadata,
        )


class PdfDocumentReader(DocumentReader):
    extensions = frozenset({".pdf"})
    media_types = frozenset({"application/pdf"})

    def parse(
        self,
        data: bytes,
        *,
        filename: str,
        media_type: str,
    ) -> ParsedDocument:
        try:
            reader = PdfReader(io.BytesIO(data))
            pages = [(page.extract_text() or "").strip() for page in reader.pages]
        except Exception as exc:
            raise DocumentParseError("Tệp PDF không hợp lệ, được mã hóa hoặc đã bị hỏng") from exc
        text = normalize_document_text("\n\n".join(page for page in pages if page))
        metadata: dict[str, object] = {"page_count": len(reader.pages)}
        if reader.metadata:
            metadata["author"] = reader.metadata.author
            metadata["subject"] = reader.metadata.subject
        return ParsedDocument(
            _stem(filename),
            text,
            "pdf",
            "application/pdf",
            metadata,
        )


class EpubReader(DocumentReader):
    extensions = frozenset({".epub"})
    media_types = frozenset({"application/epub+zip"})

    def parse(
        self,
        data: bytes,
        *,
        filename: str,
        media_type: str,
    ) -> ParsedDocument:
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                names = [
                    name
                    for name in archive.namelist()
                    if name.lower().endswith((".xhtml", ".html", ".htm"))
                ]
                names.sort(key=lambda value: PurePosixPath(value).as_posix())
                parts = [
                    _html_to_text(
                        archive.read(name).decode(
                            "utf-8",
                            errors="replace",
                        )
                    )
                    for name in names
                ]
                metadata = _read_epub_metadata(archive)
        except (OSError, zipfile.BadZipFile, KeyError) as exc:
            raise DocumentParseError("Tệp EPUB không hợp lệ hoặc đã bị hỏng") from exc
        text = normalize_document_text("\n\n".join(part for part in parts if part))
        title = str(metadata.get("title") or _stem(filename))
        return ParsedDocument(
            title,
            text,
            "epub",
            "application/epub+zip",
            metadata,
        )


def _decode_text(data: bytes) -> str:
    for encoding in ("utf-8-sig", "utf-8", "utf-16", "cp1258", "latin-1"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue
    raise DocumentParseError("Không thể xác định bảng mã của tài liệu")


def _html_to_text(value: str) -> str:
    value = re.sub(r"(?is)<(script|style).*?>.*?</\1>", "", value)
    value = re.sub(r"(?i)<br\s*/?>", "\n", value)
    value = re.sub(r"(?i)</(?:p|div|h[1-6]|li)>", "\n", value)
    return html.unescape(_TAG_RE.sub("", value))


def _read_epub_metadata(
    archive: zipfile.ZipFile,
) -> dict[str, object]:
    metadata: dict[str, object] = {}
    try:
        container = ElementTree.fromstring(archive.read("META-INF/container.xml"))
        rootfile = next(element for element in container.iter() if element.tag.endswith("rootfile"))
        package_path = rootfile.attrib["full-path"]
        package = ElementTree.fromstring(archive.read(package_path))
        for element in package.iter():
            local_name = element.tag.rsplit("}", 1)[-1]
            if local_name in {"title", "creator", "language", "identifier"} and element.text:
                metadata[local_name] = element.text.strip()
    except (KeyError, StopIteration, ElementTree.ParseError):
        pass
    return metadata


def _stem(filename: str) -> str:
    return PurePosixPath(filename.replace("\\", "/")).stem[:200] or "Tài liệu"
