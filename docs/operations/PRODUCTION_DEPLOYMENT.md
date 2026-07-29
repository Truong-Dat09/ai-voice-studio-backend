# Production deployment

## Required configuration

Use PostgreSQL, an absolute storage path, a random `SECRET_KEY` of at least 48 characters,
`APP_DEBUG=false`, `API_DOCS_ENABLED=false`, explicit CORS origins and HTTPS at the reverse proxy.

## Validation

Production configuration is validated during application startup. Unsafe configuration fails fast
before workers or plugins start. Set `PRODUCTION_VALIDATION_ENABLED=false` only for controlled
migration work, never for normal production operation.

## Deployment

1. Copy `.env.example` to `.env.production` and replace every development secret.
2. Set `DATABASE_URL=postgresql+asyncpg://ai_voice_studio:<password>@postgres/ai_voice_studio`.
3. Run database migrations with `alembic upgrade head`.
4. Start with `docker compose -f docker-compose.production.yml up -d --build`.
5. Verify `/api/v1/health/live`, `/api/v1/health/ready` and `/api/v1/operations/metrics`.

## Backup

Create a storage backup with:

```powershell
python -m app.cli.backup .\storage .\backups
```

Every archive has a SHA-256 manifest. Database backup should use `pg_dump` and must be retained
separately from application storage.
