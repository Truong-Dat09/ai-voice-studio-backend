from __future__ import annotations

from app.tts.text import normalize_text, split_text


def test_normalize_text_preserves_vietnamese_and_removes_markdown() -> None:
    result = normalize_text("# Tiêu đề\r\n\r\n  Xin   chào Việt Nam!  ")
    assert result == "Tiêu đề\nXin chào Việt Nam!"


def test_split_text_respects_chunk_limit() -> None:
    chunks = split_text("Câu đầu tiên. Câu thứ hai dài hơn. Câu cuối cùng!", max_chars=50)
    assert chunks
    assert all(len(chunk) <= 50 for chunk in chunks)
    assert " ".join(chunks) == "Câu đầu tiên. Câu thứ hai dài hơn. Câu cuối cùng!"
