from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import JobStatus, UsageType, VoiceProvider
from app.models.engine_config import EngineConfig
from app.models.job import Job
from app.models.job_attempt import JobAttempt
from app.models.tts_model import TTSModel
from app.models.usage_record import UsageRecord
from app.models.user_quota import UserQuota


class CommercialRepository:
    async def list_models(self, session: AsyncSession) -> list[TTSModel]:
        result = await session.execute(
            select(TTSModel).order_by(TTSModel.provider, TTSModel.display_name)
        )
        return list(result.scalars().all())

    async def get_model(self, session: AsyncSession, model_id: UUID) -> TTSModel | None:
        return await session.get(TTSModel, model_id)

    async def get_model_by_key(
        self, session: AsyncSession, *, provider: VoiceProvider, model_key: str
    ) -> TTSModel | None:
        result = await session.execute(
            select(TTSModel).where(
                TTSModel.provider == provider,
                TTSModel.model_key == model_key,
            )
        )
        return result.scalar_one_or_none()

    async def list_engines(self, session: AsyncSession) -> list[EngineConfig]:
        result = await session.execute(select(EngineConfig).order_by(EngineConfig.provider))
        return list(result.scalars().all())

    async def get_engine(
        self, session: AsyncSession, provider: VoiceProvider
    ) -> EngineConfig | None:
        result = await session.execute(
            select(EngineConfig).where(EngineConfig.provider == provider)
        )
        return result.scalar_one_or_none()

    async def get_quota(self, session: AsyncSession, user_id: UUID) -> UserQuota | None:
        result = await session.execute(select(UserQuota).where(UserQuota.user_id == user_id))
        return result.scalar_one_or_none()

    async def usage_totals(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        period_start: datetime,
    ) -> tuple[int, int, int]:
        result = await session.execute(
            select(
                func.coalesce(func.sum(UsageRecord.characters), 0),
                func.coalesce(func.sum(UsageRecord.storage_bytes), 0),
                func.count(UsageRecord.id),
            ).where(
                UsageRecord.user_id == user_id,
                UsageRecord.created_at >= period_start,
                UsageRecord.usage_type == UsageType.JOB_CREATED,
            )
        )
        row = result.one()
        storage_result = await session.execute(
            select(func.coalesce(func.sum(UsageRecord.storage_bytes), 0)).where(
                UsageRecord.user_id == user_id,
                UsageRecord.usage_type == UsageType.AUDIO_GENERATED,
            )
        )
        return int(row[0]), int(row[2]), int(storage_result.scalar_one())

    async def active_job_count(self, session: AsyncSession, user_id: UUID) -> int:
        result = await session.execute(
            select(func.count(Job.id)).where(
                Job.user_id == user_id,
                Job.status.in_((JobStatus.QUEUED, JobStatus.PROCESSING, JobStatus.MERGING)),
            )
        )
        return int(result.scalar_one())

    async def add_usage(self, session: AsyncSession, record: UsageRecord) -> None:
        session.add(record)
        await session.flush()

    async def next_attempt_number(self, session: AsyncSession, job_id: UUID) -> int:
        result = await session.execute(
            select(func.coalesce(func.max(JobAttempt.attempt_number), 0)).where(
                JobAttempt.job_id == job_id
            )
        )
        return int(result.scalar_one()) + 1

    async def list_attempts(self, session: AsyncSession, job_id: UUID) -> list[JobAttempt]:
        result = await session.execute(
            select(JobAttempt)
            .where(JobAttempt.job_id == job_id)
            .order_by(JobAttempt.attempt_number.desc())
        )
        return list(result.scalars().all())
