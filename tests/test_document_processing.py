from __future__ import annotations

import io
import zipfile

import pytest
from docx import Document

from app.documents.chapters import ChapterDetector
from app.documents.errors import UnsupportedDocumentFormatError
from app.documents.normalizer import normalize_document_text
from app.documents.parser import create_default_document_registry


def test_normalize_document_text_preserves_vietnamese() -> None:
    value = "  Xin   chào  \r\n\r\n\r\n Việt Nam "
    assert normalize_document_text(value) == "Xin chào\n\nViệt Nam"


def test_chapter_detector_finds_vietnamese_chapters() -> None:
    chapters = ChapterDetector().detect(
        "CHƯƠNG 1\nMở đầu câu chuyện.\n\nCHƯƠNG 2\nPhần tiếp theo.",
        fallback_title="Tác phẩm",
    )
    assert [chapter.title for chapter in chapters] == [
        "CHƯƠNG 1",
        "CHƯƠNG 2",
    ]
    assert chapters[1].content == "Phần tiếp theo."


def test_txt_reader_and_metadata() -> None:
    parsed = create_default_document_registry().parse(
        "Chương 1\nXin chào Việt Nam".encode(),
        filename="truyen.txt",
        media_type="text/plain",
    )
    assert parsed.format == "txt"
    assert parsed.title == "truyen"
    assert parsed.word_count == 6
    assert len(parsed.chapters) == 1


def test_markdown_reader_removes_markup() -> None:
    parsed = create_default_document_registry().parse(
        b"# Tieu de\n\n**Noi dung** thu nghiem",
        filename="readme.md",
        media_type="text/markdown",
    )
    assert parsed.title == "Tieu de"
    assert "**" not in parsed.content


def test_docx_reader_extracts_paragraphs() -> None:
    document = Document()
    document.core_properties.title = "Tài liệu DOCX"
    document.add_paragraph("Đoạn thứ nhất")
    document.add_paragraph("Đoạn thứ hai")
    buffer = io.BytesIO()
    document.save(buffer)
    parsed = create_default_document_registry().parse(
        buffer.getvalue(),
        filename="sample.docx",
        media_type=("application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
    )
    assert parsed.title == "Tài liệu DOCX"
    assert "Đoạn thứ hai" in parsed.content


def test_epub_reader_extracts_html_and_metadata() -> None:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr(
            "META-INF/container.xml",
            "<container xmlns='urn:oasis:names:tc:opendocument:xmlns:container'>"
            "<rootfiles><rootfile full-path='content.opf'/></rootfiles>"
            "</container>",
        )
        archive.writestr(
            "content.opf",
            "<package xmlns:dc='http://purl.org/dc/elements/1.1/'>"
            "<metadata><dc:title>Sách EPUB</dc:title></metadata>"
            "</package>",
        )
        archive.writestr(
            "chapter.xhtml",
            "<html><body><h1>Chương 1</h1><p>Nội dung sách.</p></body></html>",
        )
    parsed = create_default_document_registry().parse(
        buffer.getvalue(),
        filename="book.epub",
        media_type="application/epub+zip",
    )
    assert parsed.title == "Sách EPUB"
    assert "Nội dung sách." in parsed.content


def test_unsupported_document_format_is_rejected() -> None:
    with pytest.raises(UnsupportedDocumentFormatError):
        create_default_document_registry().parse(
            b"binary",
            filename="sample.exe",
            media_type="application/octet-stream",
        )
