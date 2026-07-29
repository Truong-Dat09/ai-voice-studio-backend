# AI Voice Studio Backend 5.0.0

## Release 15 — Sprints 24–33: Document Processing

This release adds a production-oriented document ingestion subsystem for TTS workflows.

### Included sprints

1. Document import foundation and parser registry.
2. UTF-aware TXT reader.
3. DOCX paragraph and metadata extraction.
4. PDF text and page metadata extraction.
5. Markdown cleanup and title detection.
6. EPUB extraction using the standard ZIP/XML stack.
7. Metadata normalization.
8. Vietnamese/English chapter detection.
9. Content-addressed document cache and secure source storage.
10. Authenticated Document API with project association.

### Supported formats

- `.txt`
- `.md`, `.markdown`
- `.docx`
- `.pdf`
- `.epub`

### New API

- `GET /api/v1/documents/formats`
- `POST /api/v1/documents`
- `GET /api/v1/documents`
- `GET /api/v1/documents/{document_id}`
- `GET /api/v1/documents/{document_id}/chapters`
- `DELETE /api/v1/documents/{document_id}`

### New database tables

- `documents`
- `document_chapters`

### Configuration

- `DOCUMENT_MAX_UPLOAD_BYTES` defaults to 25 MiB.

### New API key scopes

- `documents:read`
- `documents:write`
