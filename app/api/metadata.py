from __future__ import annotations

from typing import Final

API_PREFIX: Final[str] = "/api/v1"

OPENAPI_TAGS: Final[list[dict[str, str]]] = [
    {"name": "Health", "description": "Service liveness and readiness endpoints."},
    {"name": "Operations", "description": "Production metrics and operational readiness."},
    {"name": "Authentication", "description": "Authentication and token lifecycle."},
    {"name": "Users", "description": "User administration and profile management."},
    {"name": "API Keys", "description": "Long-lived service credentials."},
    {"name": "Jobs", "description": "Text-to-speech job submission and lifecycle."},
    {"name": "Job Events", "description": "Realtime job progress and event delivery."},
    {"name": "Artifacts", "description": "Generated audio artifacts and downloads."},
    {"name": "Voices", "description": "Voice catalogue and discovery."},
    {"name": "Voice Studio", "description": "Voice profiles and pronunciation dictionaries."},
    {"name": "Presets", "description": "Reusable synthesis presets."},
    {"name": "Projects", "description": "Project organization and job grouping."},
    {"name": "Documents", "description": "Document ingestion and chapter extraction."},
    {"name": "Text Processing", "description": "Vietnamese text normalization and chunking."},
    {"name": "Models", "description": "Runtime model catalogue and installation."},
    {"name": "Runtime", "description": "TTS runtime status, routing, and metrics."},
    {"name": "Engine Framework", "description": "Engine plugin framework operations."},
    {"name": "Engine Platform", "description": "Hardware and engine platform diagnostics."},
    {"name": "Commercial", "description": "Quota, usage, and commercial configuration."},
    {"name": "System", "description": "Public API discovery and build information."},
]
