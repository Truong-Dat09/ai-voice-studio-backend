from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import EngineHealth, ModelStatus, UsageType, VoiceProvider
from app.core.exceptions import ConflictException, ResourceNotFoundException, ValidationException
from app.models.engine_config import EngineConfig
from app.models.tts_model import TTSModel
from app.models.usage_record import UsageRecord
from app.models.user import User
from app.models.user_quota import UserQuota
from app.repositories.commercial_repository import CommercialRepository
from app.schemas.commercial import (
    EngineConfigResponse,
    EngineConfigUpdateRequest,
    QuotaUpdateRequest,
    TTSModelCreateRequest,
    TTSModelResponse,
    UsageSummaryResponse,
)
from app.tts.registry import EngineRegistry

_repository = CommercialRepository()


def _month_start() -> datetime:
    now = datetime.now(timezone.utc)
    return datetime(now.year, now.month, 1, tzinfo=timezone.utc)


class CommercialService:
    async def ensure_defaults(
        self,
        session: AsyncSession,
        *,
        engine_registry: EngineRegistry,
    ) -> None:
        for capabilities in engine_registry.capabilities():
            existing = await _repository.get_engine(session, capabilities.provider)
            if existing is None:
                session.add(
                    EngineConfig(
                        provider=capabilities.provider,
                        display_name=capabilities.display_name,
                        is_enabled=True,
                        health=EngineHealth.HEALTHY,
                        max_text_length=100_000,
                        timeout_seconds=900,
                        max_retries=2,
                        settings_json={},
                    )
                )
        default_model = await _repository.get_model_by_key(
            session,
            provider=VoiceProvider.DEVELOPMENT,
            model_key="development-silent-wav",
        )
        if default_model is None:
            session.add(
                TTSModel(
                    provider=VoiceProvider.DEVELOPMENT,
                    model_key="development-silent-wav",
                    display_name="Development Silent WAV",
                    version="1.0",
                    description="Model xác định dùng để kiểm thử pipeline đầu-cuối.",
                    languages_csv="vi,en",
                    status=ModelStatus.INSTALLED,
                    is_enabled=True,
                    is_default=True,
                )
            )
        await session.commit()

    async def list_models(self, session: AsyncSession) -> list[TTSModelResponse]:
        models = await _repository.list_models(session)
        return [self._model_response(item) for item in models]

    async def create_model(
        self, session: AsyncSession, payload: TTSModelCreateRequest
    ) -> TTSModelResponse:
        if (
            await _repository.get_model_by_key(
                session, provider=payload.provider, model_key=payload.model_key
            )
            is not None
        ):
            raise ConflictException("Model key đã tồn tại cho engine này")
        model = TTSModel(
            provider=payload.provider,
            model_key=payload.model_key,
            display_name=payload.display_name,
            version=payload.version,
            description=payload.description,
            local_path=payload.local_path,
            checksum_sha256=(payload.checksum_sha256.lower() if payload.checksum_sha256 else None),
            size_bytes=payload.size_bytes,
            languages_csv=",".join(sorted({item.lower() for item in payload.languages})),
            status=ModelStatus.INSTALLED if payload.local_path else ModelStatus.REGISTERED,
            is_enabled=payload.is_enabled,
            is_default=payload.is_default,
        )
        session.add(model)
        await session.commit()
        await session.refresh(model)
        return self._model_response(model)

    async def list_engines(self, session: AsyncSession) -> list[EngineConfigResponse]:
        engines = await _repository.list_engines(session)
        return [self._engine_response(item) for item in engines]

    async def update_engine(
        self,
        session: AsyncSession,
        *,
        provider: VoiceProvider,
        payload: EngineConfigUpdateRequest,
    ) -> EngineConfigResponse:
        config = await _repository.get_engine(session, provider)
        if config is None:
            raise ResourceNotFoundException("cấu hình engine", resource_id=provider.value)
        changes = payload.model_dump(exclude_unset=True)
        minimum = changes.get("supported_speed_min", config.supported_speed_min)
        maximum = changes.get("supported_speed_max", config.supported_speed_max)
        if float(minimum) > float(maximum):
            raise ValidationException("Tốc độ tối thiểu không được lớn hơn tốc độ tối đa")
        if "settings" in changes:
            changes["settings_json"] = changes.pop("settings")
        for field_name, value in changes.items():
            setattr(config, field_name, value)
        await session.commit()
        await session.refresh(config)
        return self._engine_response(config)

    async def get_or_create_quota(self, session: AsyncSession, *, user_id: UUID) -> UserQuota:
        quota = await _repository.get_quota(session, user_id)
        if quota is None:
            quota = UserQuota(user_id=user_id)
            session.add(quota)
            await session.flush()
        return quota

    async def update_quota(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        payload: QuotaUpdateRequest,
    ) -> UserQuota:
        quota = await self.get_or_create_quota(session, user_id=user_id)
        for field_name, value in payload.model_dump().items():
            setattr(quota, field_name, value)
        await session.commit()
        await session.refresh(quota)
        return quota

    async def usage_summary(self, session: AsyncSession, *, user: User) -> UsageSummaryResponse:
        quota = await self.get_or_create_quota(session, user_id=user.id)
        period_start = _month_start()
        characters, jobs, storage = await _repository.usage_totals(
            session, user_id=user.id, period_start=period_start
        )
        active = await _repository.active_job_count(session, user.id)
        return UsageSummaryResponse(
            period_start=period_start,
            characters_used=characters,
            character_limit=quota.monthly_character_limit,
            jobs_used=jobs,
            job_limit=quota.monthly_job_limit,
            storage_bytes_used=storage,
            storage_limit_bytes=quota.storage_limit_bytes,
            active_jobs=active,
            max_concurrent_jobs=quota.max_concurrent_jobs,
            is_unlimited=quota.is_unlimited,
        )

    async def enforce_job_quota(
        self,
        session: AsyncSession,
        *,
        user: User,
        character_count: int,
        requested_jobs: int = 1,
    ) -> None:
        summary = await self.usage_summary(session, user=user)
        if summary.is_unlimited:
            return
        if summary.active_jobs + requested_jobs > summary.max_concurrent_jobs:
            raise ConflictException("Bạn đã đạt giới hạn công việc đang xử lý đồng thời")
        if summary.jobs_used + requested_jobs > summary.job_limit:
            raise ConflictException("Bạn đã sử dụng hết số công việc trong tháng")
        if summary.characters_used + character_count > summary.character_limit:
            raise ConflictException("Bạn đã sử dụng hết hạn mức ký tự trong tháng")
        if summary.storage_bytes_used >= summary.storage_limit_bytes:
            raise ConflictException("Bạn đã sử dụng hết dung lượng lưu trữ")

    async def record_job_created(
        self, session: AsyncSession, *, user_id: UUID, job_id: UUID, characters: int
    ) -> None:
        await _repository.add_usage(
            session,
            UsageRecord(
                user_id=user_id,
                job_id=job_id,
                usage_type=UsageType.JOB_CREATED,
                characters=characters,
                description="Tạo công việc tổng hợp giọng nói",
            ),
        )

    async def record_audio_generated(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        job_id: UUID,
        storage_bytes: int,
    ) -> None:
        await _repository.add_usage(
            session,
            UsageRecord(
                user_id=user_id,
                job_id=job_id,
                usage_type=UsageType.AUDIO_GENERATED,
                storage_bytes=storage_bytes,
                description="Tạo file âm thanh",
            ),
        )

    @staticmethod
    def _model_response(model: TTSModel) -> TTSModelResponse:
        return TTSModelResponse(
            id=model.id,
            provider=model.provider,
            model_key=model.model_key,
            display_name=model.display_name,
            version=model.version,
            description=model.description,
            local_path=model.local_path,
            checksum_sha256=model.checksum_sha256,
            size_bytes=model.size_bytes,
            status=model.status,
            is_enabled=model.is_enabled,
            is_default=model.is_default,
            languages=[item for item in model.languages_csv.split(",") if item],
            created_at=model.created_at,
            updated_at=model.updated_at,
        )

    @staticmethod
    def _engine_response(config: EngineConfig) -> EngineConfigResponse:
        return EngineConfigResponse(
            id=config.id,
            provider=config.provider,
            display_name=config.display_name,
            is_enabled=config.is_enabled,
            health=config.health,
            max_text_length=config.max_text_length,
            timeout_seconds=config.timeout_seconds,
            max_retries=config.max_retries,
            supported_speed_min=config.supported_speed_min,
            supported_speed_max=config.supported_speed_max,
            settings=config.settings_json,
            last_error=config.last_error,
        )
