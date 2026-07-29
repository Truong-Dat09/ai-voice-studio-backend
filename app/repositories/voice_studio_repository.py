from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.voice_studio import (
    JobVoiceConfiguration,
    PronunciationDictionary,
    PronunciationRule,
    VoiceStudioProfile,
)


class VoiceStudioRepository:
    async def add_dictionary(
        self,
        session: AsyncSession,
        dictionary: PronunciationDictionary,
    ) -> PronunciationDictionary:
        session.add(dictionary)
        await session.flush()
        return dictionary

    async def list_dictionaries(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
    ) -> list[PronunciationDictionary]:
        result = await session.execute(
            select(PronunciationDictionary)
            .where(PronunciationDictionary.user_id == user_id)
            .order_by(
                PronunciationDictionary.is_default.desc(),
                PronunciationDictionary.name.asc(),
            )
        )
        return list(result.scalars().all())

    async def get_dictionary(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        dictionary_id: UUID,
    ) -> PronunciationDictionary | None:
        result = await session.execute(
            select(PronunciationDictionary).where(
                PronunciationDictionary.id == dictionary_id,
                PronunciationDictionary.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def dictionary_name_exists(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        name: str,
        exclude_id: UUID | None = None,
    ) -> bool:
        statement = select(func.count(PronunciationDictionary.id)).where(
            PronunciationDictionary.user_id == user_id,
            func.lower(PronunciationDictionary.name) == name.strip().lower(),
        )
        if exclude_id is not None:
            statement = statement.where(PronunciationDictionary.id != exclude_id)
        result = await session.execute(statement)
        return int(result.scalar_one()) > 0

    async def clear_default_dictionary(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        exclude_id: UUID | None = None,
    ) -> None:
        statement = update(PronunciationDictionary).where(
            PronunciationDictionary.user_id == user_id,
            PronunciationDictionary.is_default.is_(True),
        )
        if exclude_id is not None:
            statement = statement.where(PronunciationDictionary.id != exclude_id)
        await session.execute(statement.values(is_default=False))

    async def list_rules(
        self,
        session: AsyncSession,
        *,
        dictionary_id: UUID,
        enabled_only: bool = False,
    ) -> list[PronunciationRule]:
        statement = select(PronunciationRule).where(
            PronunciationRule.dictionary_id == dictionary_id
        )
        if enabled_only:
            statement = statement.where(PronunciationRule.is_enabled.is_(True))
        statement = statement.order_by(
            PronunciationRule.priority.asc(),
            PronunciationRule.source.asc(),
        )
        result = await session.execute(statement)
        return list(result.scalars().all())

    async def get_rule(
        self,
        session: AsyncSession,
        *,
        dictionary_id: UUID,
        rule_id: UUID,
    ) -> PronunciationRule | None:
        result = await session.execute(
            select(PronunciationRule).where(
                PronunciationRule.id == rule_id,
                PronunciationRule.dictionary_id == dictionary_id,
            )
        )
        return result.scalar_one_or_none()

    async def add_rule(
        self,
        session: AsyncSession,
        rule: PronunciationRule,
    ) -> PronunciationRule:
        session.add(rule)
        await session.flush()
        return rule

    async def add_profile(
        self,
        session: AsyncSession,
        profile: VoiceStudioProfile,
    ) -> VoiceStudioProfile:
        session.add(profile)
        await session.flush()
        return profile

    async def list_profiles(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
    ) -> list[VoiceStudioProfile]:
        result = await session.execute(
            select(VoiceStudioProfile)
            .where(VoiceStudioProfile.user_id == user_id)
            .order_by(VoiceStudioProfile.is_default.desc(), VoiceStudioProfile.name.asc())
        )
        return list(result.scalars().all())

    async def get_profile(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        profile_id: UUID,
    ) -> VoiceStudioProfile | None:
        result = await session.execute(
            select(VoiceStudioProfile).where(
                VoiceStudioProfile.id == profile_id,
                VoiceStudioProfile.user_id == user_id,
            )
        )
        return result.scalar_one_or_none()

    async def profile_name_exists(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        name: str,
        exclude_id: UUID | None = None,
    ) -> bool:
        statement = select(func.count(VoiceStudioProfile.id)).where(
            VoiceStudioProfile.user_id == user_id,
            func.lower(VoiceStudioProfile.name) == name.strip().lower(),
        )
        if exclude_id is not None:
            statement = statement.where(VoiceStudioProfile.id != exclude_id)
        result = await session.execute(statement)
        return int(result.scalar_one()) > 0

    async def clear_default_profile(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        exclude_id: UUID | None = None,
    ) -> None:
        statement = update(VoiceStudioProfile).where(
            VoiceStudioProfile.user_id == user_id,
            VoiceStudioProfile.is_default.is_(True),
        )
        if exclude_id is not None:
            statement = statement.where(VoiceStudioProfile.id != exclude_id)
        await session.execute(statement.values(is_default=False))

    async def add_job_configuration(
        self,
        session: AsyncSession,
        configuration: JobVoiceConfiguration,
    ) -> JobVoiceConfiguration:
        session.add(configuration)
        await session.flush()
        return configuration

    async def get_job_configuration(
        self,
        session: AsyncSession,
        *,
        job_id: UUID,
    ) -> JobVoiceConfiguration | None:
        result = await session.execute(
            select(JobVoiceConfiguration).where(JobVoiceConfiguration.job_id == job_id)
        )
        return result.scalar_one_or_none()
