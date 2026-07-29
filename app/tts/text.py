from __future__ import annotations

from app.text_processing import ProcessingOptions, create_default_text_processor

_PROCESSOR = create_default_text_processor()


def normalize_text(value: str) -> str:
    return _PROCESSOR.process(
        value,
        options=ProcessingOptions(
            max_chunk_chars=5000,
            min_chunk_chars=1,
            expand_numbers=False,
            expand_dates=False,
            expand_times=False,
            expand_units=False,
            expand_abbreviations=False,
        ),
    ).normalized_text.replace("\n\n", "\n")


def split_text(text: str, *, max_chars: int = 500) -> list[str]:
    result = _PROCESSOR.process(
        text,
        options=ProcessingOptions(
            max_chunk_chars=max_chars,
            min_chunk_chars=min(120, max_chars),
            expand_numbers=False,
            expand_dates=False,
            expand_times=False,
            expand_units=False,
            expand_abbreviations=False,
        ),
    )
    return [chunk.text for chunk in result.chunks]
