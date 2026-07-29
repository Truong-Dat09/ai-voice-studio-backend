from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AuditAction
from app.models.audit_log import AuditLog
from app.repositories.audit_log_repository import AuditLogRepository

_audit_log_repository = AuditLogRepository()


class AuditLogService:
    async def record(
        self,
        session: AsyncSession,
        *,
        action: AuditAction,
        user_id: UUID | None = None,
        resource_type: str | None = None,
        resource_id: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> AuditLog:
        audit_log = AuditLog(
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            metadata_json=metadata or {},
        )

        return await _audit_log_repository.add(
            session,
            audit_log,
        )
