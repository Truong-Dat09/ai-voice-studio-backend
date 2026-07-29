from __future__ import annotations


class DocumentParseError(ValueError):
    """Raised when an uploaded document cannot be parsed safely."""


class UnsupportedDocumentFormatError(DocumentParseError):
    """Raised when no parser is registered for a document format."""
