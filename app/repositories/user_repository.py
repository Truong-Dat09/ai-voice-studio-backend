from __future__ import annotations

from uuid import UUID

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.enums import UserRole, UserStatus
from app.models.user import User


class UserRepository:
    async def get_by_id(
        self,
        session: AsyncSession,
        user_id: UUID,
    ) -> User | None:
        statement = select(User).where(User.id == user_id)
        result = await session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_email(
        self,
        session: AsyncSession,
        email: str,
    ) -> User | None:
        statement = select(User).where(User.email == email)
        result = await session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_username(
        self,
        session: AsyncSession,
        username: str,
    ) -> User | None:
        statement = select(User).where(User.username == username)
        result = await session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_email_or_username(
        self,
        session: AsyncSession,
        *,
        email: str,
        username: str,
    ) -> User | None:
        statement = select(User).where(
            or_(
                User.email == email,
                User.username == username,
            )
        )
        result = await session.execute(statement)
        return result.scalar_one_or_none()

    async def list_users(
        self,
        session: AsyncSession,
        *,
        offset: int,
        limit: int,
        search: str | None = None,
        role: UserRole | None = None,
        status: UserStatus | None = None,
    ) -> list[User]:
        statement = select(User)

        if search:
            pattern = f"%{search.strip().lower()}%"
            statement = statement.where(
                or_(
                    func.lower(User.username).like(pattern),
                    func.lower(User.email).like(pattern),
                    func.lower(func.coalesce(User.display_name, "")).like(pattern),
                )
            )

        if role is not None:
            statement = statement.where(User.role == role)

        if status is not None:
            statement = statement.where(User.status == status)

        statement = statement.order_by(User.created_at.desc()).offset(offset).limit(limit)
        result = await session.execute(statement)
        return list(result.scalars().all())

    async def count_users(
        self,
        session: AsyncSession,
        *,
        search: str | None = None,
        role: UserRole | None = None,
        status: UserStatus | None = None,
    ) -> int:
        statement = select(func.count(User.id))

        if search:
            pattern = f"%{search.strip().lower()}%"
            statement = statement.where(
                or_(
                    func.lower(User.username).like(pattern),
                    func.lower(User.email).like(pattern),
                    func.lower(func.coalesce(User.display_name, "")).like(pattern),
                )
            )

        if role is not None:
            statement = statement.where(User.role == role)

        if status is not None:
            statement = statement.where(User.status == status)

        result = await session.execute(statement)
        return int(result.scalar_one())

    async def add(
        self,
        session: AsyncSession,
        user: User,
    ) -> User:
        session.add(user)
        await session.flush()
        return user

    async def delete(
        self,
        session: AsyncSession,
        user: User,
    ) -> None:
        await session.delete(user)
        await session.flush()
