# Phase 7 Complete — Production REST API

Phase 7 consolidates the backend HTTP surface into a production-oriented, versioned API.

## Delivered

- Central `/api/v1` router composition without duplicated registration in `app.main`.
- Stable system discovery endpoint at `GET /api/v1/system/info`.
- Curated OpenAPI tags and descriptions for the commercial API surface.
- Configurable Swagger, ReDoc, and OpenAPI exposure through `API_DOCS_ENABLED`.
- Standard JSON error envelopes for request validation, HTTP errors, application errors,
  and unhandled failures.
- Restored `app.models` to source packages and fixed the overly broad `models/` ignore rule.
- Added Phase 7 contract tests for API versioning, OpenAPI metadata, and error responses.

## Validation gate

Run on the supported Python 3.10 Windows environment:

```powershell
python -m ruff check .
python -m mypy app
python -m pytest -q
```

Phase 7 is lockable only after all three commands pass.
