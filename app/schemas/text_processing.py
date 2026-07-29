from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field, model_validator


class TextProcessingPreviewRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(min_length=1, max_length=250_000)
    language: str = Field(default="vi", pattern=r"^[a-z]{2,3}(?:-[A-Z]{2})?$")
    max_chunk_chars: int = Field(default=500, ge=100, le=5000)
    min_chunk_chars: int = Field(default=120, ge=1, le=5000)
    expand_numbers: bool = True
    expand_dates: bool = True
    expand_times: bool = True
    expand_units: bool = True
    expand_abbreviations: bool = True

    @model_validator(mode="after")
    def validate_chunk_limits(self) -> TextProcessingPreviewRequest:
        if self.min_chunk_chars > self.max_chunk_chars:
            raise ValueError("min_chunk_chars không được lớn hơn max_chunk_chars")
        return self


class TextChunkPreview(BaseModel):
    model_config = ConfigDict(frozen=True)

    index: int = Field(ge=0)
    text: str
    character_count: int = Field(ge=1)
    sentence_count: int = Field(ge=1)
    estimated_pause_ms: int = Field(ge=0)


class TextProcessingPreviewResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    normalized_text: str
    chunks: list[TextChunkPreview]
    original_character_count: int = Field(ge=0)
    normalized_character_count: int = Field(ge=0)
    sentence_count: int = Field(ge=1)
    replacements: dict[str, int]
