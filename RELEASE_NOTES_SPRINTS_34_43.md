# AI Voice Studio Backend 6.0.0

## Sprints 34-43 — Text Processing Engine

1. Vietnamese Unicode and whitespace normalization.
2. Abbreviation expansion with a deterministic dictionary.
3. Vietnamese integer and decimal verbalization.
4. Date expansion with calendar validation.
5. Time expansion for 24-hour input.
6. Measurement and technical unit expansion.
7. Sentence boundary detection and pause estimation.
8. Smart sentence-aware chunking with long-sentence fallback.
9. Text-processing preview API for desktop/web clients.
10. TTS pipeline integration so all jobs use the same processing engine.

New endpoint:

- `POST /api/v1/text-processing/preview`

The endpoint requires authentication and returns normalized text, replacement counters,
sentence statistics, and the exact chunks that will be sent to a TTS engine.
