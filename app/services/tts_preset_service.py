from __future__ import annotations

from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import AuditAction, OutputFormat, VoiceProvider
from app.core.exceptions import ConflictException, ResourceNotFoundException, ValidationException
from app.models.tts_preset import TTSPreset
from app.models.user import User
from app.repositories.tts_preset_repository import TTSPresetRepository
from app.schemas.preset import PresetCreateRequest, PresetResponse, PresetUpdateRequest
from app.services.audit_log_service import AuditLogService
from app.tts.engine import SynthesisRequest
from app.tts.registry import EngineNotAvailableError, EngineRegistry
from app.tts.voices import VoiceCatalog, VoiceNotFoundError

_repository = TTSPresetRepository()
_audit_log_service = AuditLogService()


class TTSPresetService:
    async def list_presets(
        self,
        session: AsyncSession,
        *,
        user: User,
    ) -> list[PresetResponse]:
        presets = await _repository.list_for_user(session, user_id=user.id)
        return [PresetResponse.model_validate(preset) for preset in presets]

    async def get_preset(
        self,
        session: AsyncSession,
        *,
        user: User,
        preset_id: UUID,
    ) -> TTSPreset:
        preset = await _repository.get_for_user(
            session,
            preset_id=preset_id,
            user_id=user.id,
        )
        if preset is None:
            raise ResourceNotFoundException(
                "cấu hình giọng đọc",
                resource_id=str(preset_id),
            )
        return preset

    async def create(
        self,
        session: AsyncSession,
        *,
        user: User,
        payload: PresetCreateRequest,
        engine_registry: EngineRegistry,
        voice_catalog: VoiceCatalog,
        ip_address: str | None,
        user_agent: str | None,
    ) -> TTSPreset:
        await self._validate_unique_name(session, user_id=user.id, name=payload.name)
        self.validate_settings(
            engine_registry=engine_registry,
            voice_catalog=voice_catalog,
            engine=payload.engine,
            voice=payload.voice,
            language=payload.language,
            output_format=payload.output_format,
            sample_rate=payload.sample_rate,
            speed=payload.speed,
            volume=payload.volume,
        )
        if payload.is_default:
            await _repository.clear_default(session, user_id=user.id)

        preset = TTSPreset(user_id=user.id, **payload.model_dump())
        await _repository.add(session, preset)
        await _audit_log_service.record(
            session,
            action=AuditAction.CREATE,
            user_id=user.id,
            resource_type="tts_preset",
            resource_id=str(preset.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await session.commit()
        await session.refresh(preset)
        return preset

    async def update(
        self,
        session: AsyncSession,
        *,
        user: User,
        preset_id: UUID,
        payload: PresetUpdateRequest,
        engine_registry: EngineRegistry,
        voice_catalog: VoiceCatalog,
        ip_address: str | None,
        user_agent: str | None,
    ) -> TTSPreset:
        preset = await self.get_preset(session, user=user, preset_id=preset_id)
        changes = payload.model_dump(exclude_unset=True)

        new_name = changes.get("name")
        if isinstance(new_name, str) and new_name.lower() != preset.name.lower():
            await self._validate_unique_name(
                session,
                user_id=user.id,
                name=new_name,
                exclude_id=preset.id,
            )

        engine = payload.engine if payload.engine is not None else preset.engine
        voice = payload.voice if payload.voice is not None else preset.voice
        language = payload.language if payload.language is not None else preset.language
        output_format = (
            payload.output_format if payload.output_format is not None else preset.output_format
        )
        sample_rate = payload.sample_rate if payload.sample_rate is not None else preset.sample_rate
        speed = payload.speed if payload.speed is not None else preset.speed
        volume = payload.volume if payload.volume is not None else preset.volume
        self.validate_settings(
            engine_registry=engine_registry,
            voice_catalog=voice_catalog,
            engine=engine,
            voice=voice,
            language=language,
            output_format=output_format,
            sample_rate=sample_rate,
            speed=speed,
            volume=volume,
        )

        if changes.get("is_default") is True:
            await _repository.clear_default(
                session,
                user_id=user.id,
                exclude_id=preset.id,
            )

        for field_name, value in changes.items():
            setattr(preset, field_name, value)

        await _audit_log_service.record(
            session,
            action=AuditAction.UPDATE,
            user_id=user.id,
            resource_type="tts_preset",
            resource_id=str(preset.id),
            ip_address=ip_address,
            user_agent=user_agent,
            metadata={"fields": sorted(changes)},
        )
        await session.commit()
        await session.refresh(preset)
        return preset

    async def delete(
        self,
        session: AsyncSession,
        *,
        user: User,
        preset_id: UUID,
        ip_address: str | None,
        user_agent: str | None,
    ) -> None:
        preset = await self.get_preset(session, user=user, preset_id=preset_id)
        if preset.is_default:
            raise ConflictException("Không thể xóa cấu hình mặc định; hãy chọn cấu hình khác trước")
        await _repository.delete(session, preset)
        await _audit_log_service.record(
            session,
            action=AuditAction.DELETE,
            user_id=user.id,
            resource_type="tts_preset",
            resource_id=str(preset.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        await session.commit()

    @staticmethod
    def validate_settings(
        *,
        engine_registry: EngineRegistry,
        voice_catalog: VoiceCatalog,
        engine: VoiceProvider,
        voice: str,
        language: str,
        output_format: OutputFormat,
        sample_rate: int,
        speed: float,
        volume: float,
    ) -> None:
        try:
            tts_engine = engine_registry.get(engine)
            voice_catalog.resolve(voice_id=voice, provider=engine, language=language)
            tts_engine.validate_request(
                SynthesisRequest(
                    text="validation",
                    output_path=Path("validation.wav"),
                    sample_rate=sample_rate,
                    speed=speed,
                    volume=volume,
                    voice_id=voice,
                    language=language,
                    output_format=output_format,
                )
            )
        except (EngineNotAvailableError, VoiceNotFoundError, ValueError) as exception:
            raise ValidationException(str(exception)) from exception

    async def _validate_unique_name(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        name: str,
        exclude_id: UUID | None = None,
    ) -> None:
        if await _repository.name_exists(
            session,
            user_id=user_id,
            name=name,
            exclude_id=exclude_id,
        ):
            raise ConflictException("Bạn đã có cấu hình giọng đọc với tên này")
