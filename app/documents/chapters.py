from __future__ import annotations

import re

from app.documents.types import ParsedChapter

_HEADING_PATTERNS = (
    re.compile(
        r"^(?:chương|chapter)\s+[0-9ivxlcdm]+(?:[.:\-]\s*.*)?$",
        re.IGNORECASE,
    ),
    re.compile(
        r"^(?:phần|part)\s+[0-9ivxlcdm]+(?:[.:\-]\s*.*)?$",
        re.IGNORECASE,
    ),
    re.compile(r"^[A-ZÀ-Ỹ0-9][A-ZÀ-Ỹ0-9 \-']{3,80}$"),
)


class ChapterDetector:
    def detect(self, text: str, *, fallback_title: str) -> list[ParsedChapter]:
        lines = text.splitlines()
        headings: list[tuple[int, str]] = [
            (index, line.strip()) for index, line in enumerate(lines) if self._is_heading(line)
        ]
        if not headings:
            content = text.strip()
            return [
                self._build_chapter(
                    index=0,
                    title=fallback_title,
                    content=content,
                    start_offset=0,
                    end_offset=len(text),
                )
            ]

        chapters: list[ParsedChapter] = []
        for chapter_index, (line_index, title) in enumerate(headings):
            next_line_index = (
                headings[chapter_index + 1][0] if chapter_index + 1 < len(headings) else len(lines)
            )
            content = "\n".join(lines[line_index + 1 : next_line_index]).strip()
            start_offset = sum(len(line) + 1 for line in lines[:line_index])
            end_offset = sum(len(line) + 1 for line in lines[:next_line_index])
            chapters.append(
                self._build_chapter(
                    index=chapter_index,
                    title=title,
                    content=content,
                    start_offset=start_offset,
                    end_offset=min(end_offset, len(text)),
                )
            )
        return chapters

    @staticmethod
    def _is_heading(line: str) -> bool:
        candidate = line.strip()
        if not candidate or len(candidate) > 120:
            return False
        return any(pattern.fullmatch(candidate) for pattern in _HEADING_PATTERNS)

    @staticmethod
    def _build_chapter(
        *,
        index: int,
        title: str,
        content: str,
        start_offset: int,
        end_offset: int,
    ) -> ParsedChapter:
        return ParsedChapter(
            index=index,
            title=title,
            content=content,
            start_offset=start_offset,
            end_offset=end_offset,
            word_count=len(content.split()),
            character_count=len(content),
        )
