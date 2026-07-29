from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit_log import AuditLog


class AuditLogRepository:
    async def add(
        self,
        session: AsyncSession,
        audit_log: AuditLog,
    ) -> AuditLog:
        session.add(audit_log)
        await session.flush()
        return audit_log
