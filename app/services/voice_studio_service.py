from __future__ import annotations

import json
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import ConflictException, ResourceNotFoundException, ValidationException
from app.models.job import Job
from app.models.user import User
from app.models.voice_studio import (
    JobVoiceConfiguration,
    PronunciationDictionary,
    PronunciationRule,
    VoiceStudioProfile,
)
from app.repositories.job_repository import JobRepository
from app.repositories.voice_studio_repository import VoiceStudioRepository
from app.schemas.voice_studio import (
    CreateJobFromVoiceProfileRequest,
    PronunciationDictionaryCreateRequest,
    PronunciationDictionaryUpdateRequest,
    PronunciationRuleCreateRequest,
    PronunciationRuleUpdateRequest,
    VoiceStudioPreviewResponse,
    VoiceStudioProfileCreateRequest,
    VoiceStudioProfileUpdateRequest,
)
from app.text_processing.pronunciation import PronunciationEngine, PronunciationRuleSpec
from app.tts.engine import SynthesisRequest
from app.tts.registry import EngineRegistry
from app.tts.voices import VoiceCatalog

_repository = VoiceStudioRepository()
_job_repository = JobRepository()
_pronunciation_engine = PronunciationEngine()


class VoiceStudioService:
    async def list_dictionaries(
        self,
        session: AsyncSession,
        *,
        user: User,
    ) -> list[PronunciationDictionary]:
        return await _repository.list_dictionaries(session, user_id=user.id)

    async def get_dictionary(
        self,
        session: AsyncSession,
        *,
        user: User,
        dictionary_id: UUID,
    ) -> PronunciationDictionary:
        dictionary = await _repository.get_dictionary(
            session,
            user_id=user.id,
            dictionary_id=dictionary_id,
        )
        if dictionary is None:
            raise ResourceNotFoundException("từ điển phát âm", resource_id=str(dictionary_id))
        return dictionary

    async def create_dictionary(
        self,
        session: AsyncSession,
        *,
        user: User,
        payload: PronunciationDictionaryCreateRequest,
    ) -> PronunciationDictionary:
        if await _repository.dictionary_name_exists(
            session,
            user_id=user.id,
            name=payload.name,
        ):
            raise ConflictException("Bạn đã có từ điển với tên này")
        if payload.is_default:
            await _repository.clear_default_dictionary(session, user_id=user.id)
        dictionary = PronunciationDictionary(user_id=user.id, **payload.model_dump())
        await _repository.add_dictionary(session, dictionary)
        await session.commit()
        await session.refresh(dictionary)
        return dictionary

    async def update_dictionary(
        self,
        session: AsyncSession,
        *,
        user: User,
        dictionary_id: UUID,
        payload: PronunciationDictionaryUpdateRequest,
    ) -> PronunciationDictionary:
        dictionary = await self.get_dictionary(
            session,
            user=user,
            dictionary_id=dictionary_id,
        )
        changes = payload.model_dump(exclude_unset=True)
        new_name = changes.get("name")
        if (
            isinstance(new_name, str)
            and new_name.lower() != dictionary.name.lower()
            and await _repository.dictionary_name_exists(
                session,
                user_id=user.id,
                name=new_name,
                exclude_id=dictionary.id,
            )
        ):
            raise ConflictException("Bạn đã có từ điển với tên này")
        if changes.get("is_default") is True:
            await _repository.clear_default_dictionary(
                session,
                user_id=user.id,
                exclude_id=dictionary.id,
            )
        for field_name, value in changes.items():
            setattr(dictionary, field_name, value)
        await session.commit()
        await session.refresh(dictionary)
        return dictionary

    async def delete_dictionary(
        self,
        session: AsyncSession,
        *,
        user: User,
        dictionary_id: UUID,
    ) -> None:
        dictionary = await self.get_dictionary(
            session,
            user=user,
            dictionary_id=dictionary_id,
        )
        if dictionary.is_default:
            raise ConflictException("Không thể xóa từ điển mặc định")
        await session.delete(dictionary)
        await session.commit()

    async def list_rules(
        self,
        session: AsyncSession,
        *,
        user: User,
        dictionary_id: UUID,
    ) -> list[PronunciationRule]:
        await self.get_dictionary(session, user=user, dictionary_id=dictionary_id)
        return await _repository.list_rules(session, dictionary_id=dictionary_id)

    async def create_rule(
        self,
        session: AsyncSession,
        *,
        user: User,
        dictionary_id: UUID,
        payload: PronunciationRuleCreateRequest,
    ) -> PronunciationRule:
        await self.get_dictionary(session, user=user, dictionary_id=dictionary_id)
        rule = PronunciationRule(dictionary_id=dictionary_id, **payload.model_dump())
        await _repository.add_rule(session, rule)
        await session.commit()
        await session.refresh(rule)
        return rule

    async def update_rule(
        self,
        session: AsyncSession,
        *,
        user: User,
        dictionary_id: UUID,
        rule_id: UUID,
        payload: PronunciationRuleUpdateRequest,
    ) -> PronunciationRule:
        await self.get_dictionary(session, user=user, dictionary_id=dictionary_id)
        rule = await _repository.get_rule(
            session,
            dictionary_id=dictionary_id,
            rule_id=rule_id,
        )
        if rule is None:
            raise ResourceNotFoundException("quy tắc phát âm", resource_id=str(rule_id))
        for field_name, value in payload.model_dump(exclude_unset=True).items():
            setattr(rule, field_name, value)
        await session.commit()
        await session.refresh(rule)
        return rule

    async def delete_rule(
        self,
        session: AsyncSession,
        *,
        user: User,
        dictionary_id: UUID,
        rule_id: UUID,
    ) -> None:
        await self.get_dictionary(session, user=user, dictionary_id=dictionary_id)
        rule = await _repository.get_rule(
            session,
            dictionary_id=dictionary_id,
            rule_id=rule_id,
        )
        if rule is None:
            raise ResourceNotFoundException("quy tắc phát âm", resource_id=str(rule_id))
        await session.delete(rule)
        await session.commit()

    async def preview_pronunciation(
        self,
        session: AsyncSession,
        *,
        user: User,
        text: str,
        dictionary_id: UUID | None,
    ) -> VoiceStudioPreviewResponse:
        rules = await self._rule_specs(
            session,
            user=user,
            dictionary_id=dictionary_id,
        )
        result = _pronunciation_engine.apply(text, rules)
        return VoiceStudioPreviewResponse(
            original_text=text,
            processed_text=result.text,
            replacements=result.replacements,
        )

    async def list_profiles(
        self,
        session: AsyncSession,
        *,
        user: User,
    ) -> list[VoiceStudioProfile]:
        return await _repository.list_profiles(session, user_id=user.id)

    async def get_profile(
        self,
        session: AsyncSession,
        *,
        user: User,
        profile_id: UUID,
    ) -> VoiceStudioProfile:
        profile = await _repository.get_profile(
            session,
            user_id=user.id,
            profile_id=profile_id,
        )
        if profile is None:
            raise ResourceNotFoundException("hồ sơ giọng đọc", resource_id=str(profile_id))
        return profile

    async def create_profile(
        self,
        session: AsyncSession,
        *,
        user: User,
        payload: VoiceStudioProfileCreateRequest,
        engine_registry: EngineRegistry,
        voice_catalog: VoiceCatalog,
    ) -> VoiceStudioProfile:
        await self._validate_profile_payload(
            session,
            user=user,
            payload=payload,
            engine_registry=engine_registry,
            voice_catalog=voice_catalog,
        )
        if await _repository.profile_name_exists(
            session,
            user_id=user.id,
            name=payload.name,
        ):
            raise ConflictException("Bạn đã có hồ sơ giọng đọc với tên này")
        if payload.is_default:
            await _repository.clear_default_profile(session, user_id=user.id)
        profile = VoiceStudioProfile(user_id=user.id, **payload.model_dump())
        await _repository.add_profile(session, profile)
        await session.commit()
        await session.refresh(profile)
        return profile

    async def update_profile(
        self,
        session: AsyncSession,
        *,
        user: User,
        profile_id: UUID,
        payload: VoiceStudioProfileUpdateRequest,
        engine_registry: EngineRegistry,
        voice_catalog: VoiceCatalog,
    ) -> VoiceStudioProfile:
        profile = await self.get_profile(session, user=user, profile_id=profile_id)
        changes = payload.model_dump(exclude_unset=True)
        new_name = changes.get("name")
        if (
            isinstance(new_name, str)
            and new_name.lower() != profile.name.lower()
            and await _repository.profile_name_exists(
                session,
                user_id=user.id,
                name=new_name,
                exclude_id=profile.id,
            )
        ):
            raise ConflictException("Bạn đã có hồ sơ giọng đọc với tên này")
        merged = {
            "name": profile.name,
            "description": profile.description,
            "voice": profile.voice,
            "language": profile.language,
            "engine": profile.engine,
            "output_format": profile.output_format,
            "speaking_style": profile.speaking_style,
            "emotion": profile.emotion,
            "speed": profile.speed,
            "volume": profile.volume,
            "pitch": profile.pitch,
            "stability": profile.stability,
            "similarity_boost": profile.similarity_boost,
            "style_intensity": profile.style_intensity,
            "use_speaker_boost": profile.use_speaker_boost,
            "sample_rate": profile.sample_rate,
            "pause_short_ms": profile.pause_short_ms,
            "pause_sentence_ms": profile.pause_sentence_ms,
            "pause_long_ms": profile.pause_long_ms,
            "pronunciation_dictionary_id": profile.pronunciation_dictionary_id,
            "is_default": profile.is_default,
            **changes,
        }
        validated = VoiceStudioProfileCreateRequest.model_validate(merged)
        await self._validate_profile_payload(
            session,
            user=user,
            payload=validated,
            engine_registry=engine_registry,
            voice_catalog=voice_catalog,
        )
        if changes.get("is_default") is True:
            await _repository.clear_default_profile(
                session,
                user_id=user.id,
                exclude_id=profile.id,
            )
        for field_name, value in changes.items():
            setattr(profile, field_name, value)
        await session.commit()
        await session.refresh(profile)
        return profile

    async def delete_profile(
        self,
        session: AsyncSession,
        *,
        user: User,
        profile_id: UUID,
    ) -> None:
        profile = await self.get_profile(session, user=user, profile_id=profile_id)
        if profile.is_default:
            raise ConflictException("Không thể xóa hồ sơ giọng đọc mặc định")
        await session.delete(profile)
        await session.commit()

    async def create_job_from_profile(
        self,
        session: AsyncSession,
        *,
        user: User,
        profile: VoiceStudioProfile,
        payload: CreateJobFromVoiceProfileRequest,
        engine_registry: EngineRegistry,
        voice_catalog: VoiceCatalog,
    ) -> Job:
        voice_catalog.resolve(
            voice_id=profile.voice,
            provider=profile.engine,
            language=profile.language,
        )
        engine_registry.get(profile.engine).validate_request(
            SynthesisRequest(
                text=payload.text,
                output_path=Path("validation.wav"),
                sample_rate=profile.sample_rate,
                speed=profile.speed,
                volume=profile.volume,
                voice_id=profile.voice,
                language=profile.language,
                output_format=profile.output_format,
                pitch=profile.pitch,
                stability=profile.stability,
                similarity_boost=profile.similarity_boost,
                style_intensity=profile.style_intensity,
                use_speaker_boost=profile.use_speaker_boost,
                speaking_style=profile.speaking_style,
                emotion=profile.emotion,
            )
        )
        rules = await self._rule_specs(
            session,
            user=user,
            dictionary_id=profile.pronunciation_dictionary_id,
        )
        job = Job(
            user_id=user.id,
            title=payload.title,
            text=payload.text,
            voice=profile.voice,
            language=profile.language,
            engine=profile.engine,
            output_format=profile.output_format,
            speed=profile.speed,
            volume=profile.volume,
            sample_rate=profile.sample_rate,
        )
        await _job_repository.add(session, job)
        snapshot = [
            {
                "source": rule.source,
                "replacement": rule.replacement,
                "match_type": rule.match_type.value,
                "case_sensitive": rule.case_sensitive,
                "priority": rule.priority,
            }
            for rule in rules
        ]
        configuration = JobVoiceConfiguration(
            job_id=job.id,
            profile_id=profile.id,
            speaking_style=profile.speaking_style,
            emotion=profile.emotion,
            pitch=profile.pitch,
            stability=profile.stability,
            similarity_boost=profile.similarity_boost,
            style_intensity=profile.style_intensity,
            use_speaker_boost=profile.use_speaker_boost,
            pause_short_ms=profile.pause_short_ms,
            pause_sentence_ms=profile.pause_sentence_ms,
            pause_long_ms=profile.pause_long_ms,
            pronunciation_rules=snapshot,
            source_profile_snapshot=json.dumps(
                {
                    "name": profile.name,
                    "voice": profile.voice,
                    "engine": profile.engine.value,
                    "language": profile.language,
                },
                ensure_ascii=False,
            ),
        )
        await _repository.add_job_configuration(session, configuration)
        await session.commit()
        await session.refresh(job)
        return job

    async def _validate_profile_payload(
        self,
        session: AsyncSession,
        *,
        user: User,
        payload: VoiceStudioProfileCreateRequest,
        engine_registry: EngineRegistry,
        voice_catalog: VoiceCatalog,
    ) -> None:
        voice_catalog.resolve(
            voice_id=payload.voice,
            provider=payload.engine,
            language=payload.language,
        )
        engine_registry.get(payload.engine).validate_request(
            SynthesisRequest(
                text="validation",
                output_path=Path("validation.wav"),
                sample_rate=payload.sample_rate,
                speed=payload.speed,
                volume=payload.volume,
                voice_id=payload.voice,
                language=payload.language,
                output_format=payload.output_format,
                pitch=payload.pitch,
                stability=payload.stability,
                similarity_boost=payload.similarity_boost,
                style_intensity=payload.style_intensity,
                use_speaker_boost=payload.use_speaker_boost,
                speaking_style=payload.speaking_style,
                emotion=payload.emotion,
            )
        )
        if payload.pronunciation_dictionary_id is not None:
            dictionary = await self.get_dictionary(
                session,
                user=user,
                dictionary_id=payload.pronunciation_dictionary_id,
            )
            if (
                dictionary.language.split("-", maxsplit=1)[0]
                != payload.language.split("-", maxsplit=1)[0]
            ):
                raise ValidationException(
                    "Ngôn ngữ của từ điển phát âm không khớp với hồ sơ giọng đọc"
                )

    async def _rule_specs(
        self,
        session: AsyncSession,
        *,
        user: User,
        dictionary_id: UUID | None,
    ) -> list[PronunciationRuleSpec]:
        if dictionary_id is None:
            return []
        await self.get_dictionary(session, user=user, dictionary_id=dictionary_id)
        rules = await _repository.list_rules(
            session,
            dictionary_id=dictionary_id,
            enabled_only=True,
        )
        return [
            PronunciationRuleSpec(
                source=rule.source,
                replacement=rule.replacement,
                match_type=rule.match_type,
                case_sensitive=rule.case_sensitive,
                priority=rule.priority,
            )
            for rule in rules
        ]
