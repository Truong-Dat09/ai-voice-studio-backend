from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.tts_preset import TTSPreset


class TTSPresetRepository:
    async def add(self, session: AsyncSession, preset: TTSPreset) -> TTSPreset:
        session.add(preset)
        await session.flush()
        return preset

    async def get_for_user(
        self,
        session: AsyncSession,
        *,
        preset_id: UUID,
        user_id: UUID,
    ) -> TTSPreset | None:
        statement = select(TTSPreset).where(
            TTSPreset.id == preset_id,
            TTSPreset.user_id == user_id,
        )
        result = await session.execute(statement)
        return result.scalar_one_or_none()

    async def list_for_user(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
    ) -> list[TTSPreset]:
        statement = (
            select(TTSPreset)
            .where(TTSPreset.user_id == user_id)
            .order_by(TTSPreset.is_default.desc(), TTSPreset.name.asc())
        )
        result = await session.execute(statement)
        return list(result.scalars().all())

    async def name_exists(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        name: str,
        exclude_id: UUID | None = None,
    ) -> bool:
        statement = select(func.count(TTSPreset.id)).where(
            TTSPreset.user_id == user_id,
            func.lower(TTSPreset.name) == name.strip().lower(),
        )
        if exclude_id is not None:
            statement = statement.where(TTSPreset.id != exclude_id)
        result = await session.execute(statement)
        return int(result.scalar_one()) > 0

    async def clear_default(
        self,
        session: AsyncSession,
        *,
        user_id: UUID,
        exclude_id: UUID | None = None,
    ) -> None:
        statement = update(TTSPreset).where(
            TTSPreset.user_id == user_id,
            TTSPreset.is_default.is_(True),
        )
        if exclude_id is not None:
            statement = statement.where(TTSPreset.id != exclude_id)
        await session.execute(statement.values(is_default=False))

    async def delete(self, session: AsyncSession, preset: TTSPreset) -> None:
        await session.delete(preset)
        await session.flush()
