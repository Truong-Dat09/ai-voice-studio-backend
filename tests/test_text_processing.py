from __future__ import annotations

import pytest

from app.schemas.text_processing import TextProcessingPreviewRequest
from app.services.text_processing_service import TextProcessingService
from app.text_processing import ProcessingOptions, create_default_text_processor
from app.text_processing.datetime_vi import VietnameseDateTimeExpander
from app.text_processing.numbers_vi import decimal_to_vietnamese, integer_to_vietnamese
from app.text_processing.units_vi import VietnameseUnitExpander


def test_vietnamese_integer_expansion() -> None:
    assert integer_to_vietnamese(0) == "không"
    assert integer_to_vietnamese(15) == "mười lăm"
    assert integer_to_vietnamese(21) == "hai mươi mốt"
    assert integer_to_vietnamese(105) == "một trăm lẻ năm"
    assert integer_to_vietnamese(2026) == "hai nghìn không trăm hai mươi sáu"


def test_vietnamese_decimal_expansion() -> None:
    assert decimal_to_vietnamese("12,5") == "mười hai phẩy năm"
    assert decimal_to_vietnamese("-3.14") == "âm ba phẩy một bốn"


def test_date_and_time_expansion() -> None:
    expander = VietnameseDateTimeExpander()
    text, date_count = expander.expand_dates("Ngày 20/11/2026")
    text, time_count = expander.expand_times(f"{text} lúc 12:30")
    assert date_count == 1
    assert time_count == 1
    assert "ngày hai mươi tháng mười một" in text
    assert "mười hai giờ ba mươi phút" in text


def test_unit_expansion() -> None:
    text, count = VietnameseUnitExpander().expand("10kg, 5km và 25%")
    assert count == 3
    assert "mười ki lô gam" in text
    assert "năm ki lô mét" in text
    assert "hai mươi lăm phần trăm" in text


def test_processor_normalizes_and_chunks_vietnamese_text() -> None:
    processor = create_default_text_processor()
    result = processor.process(
        "TP.HCM ngày 20/11/2026 có nhiệt độ 30°C. Đây là câu thứ 2!",
        options=ProcessingOptions(max_chunk_chars=120, min_chunk_chars=20),
    )
    assert "Thành phố Hồ Chí Minh" in result.normalized_text
    assert "ba mươi độ C" in result.normalized_text
    assert result.sentence_count == 2
    assert result.chunks
    assert all(chunk.character_count <= 120 for chunk in result.chunks)


def test_processor_preserves_sentence_boundaries() -> None:
    processor = create_default_text_processor()
    result = processor.process(
        ("Câu thứ nhất kết thúc ở đây. Câu thứ hai cũng đầy đủ. Câu cuối cùng."),
        options=ProcessingOptions(
            max_chunk_chars=50,
            min_chunk_chars=1,
            expand_numbers=False,
        ),
    )
    assert len(result.chunks) >= 2
    assert all(chunk.text[-1] in ".!?…" for chunk in result.chunks)


def test_preview_service_returns_stable_contract() -> None:
    service = TextProcessingService(create_default_text_processor())
    response = service.preview(
        TextProcessingPreviewRequest(
            text="Hẹn lúc 09:30 ngày 01/08/2026.",
            max_chunk_chars=200,
            min_chunk_chars=10,
        )
    )
    assert response.sentence_count == 1
    assert response.chunks[0].index == 0
    assert response.replacements["dates"] == 1
    assert response.replacements["times"] == 1


def test_preview_schema_rejects_inverted_chunk_limits() -> None:
    with pytest.raises(ValueError):
        TextProcessingPreviewRequest(
            text="Nội dung",
            max_chunk_chars=100,
            min_chunk_chars=101,
        )
