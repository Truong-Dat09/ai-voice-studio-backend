# Sprint 14 — Production HTTP Hardening

Version 3.6.0 introduces a request-correlation and HTTP hardening layer.

## Added

- Stable `X-Request-ID` correlation for every HTTP response.
- Request IDs propagated into structured API error payloads.
- Server-side request duration logging and `Server-Timing` response metadata.
- Baseline security headers: `nosniff`, frame denial, referrer restrictions and browser permission restrictions.
- `Cache-Control: no-store` for API responses.
- Validation and replacement of oversized client-provided request IDs.
- Unit tests covering generated, preserved and rejected request identifiers.

No database migration is required.
