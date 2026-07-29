from __future__ import annotations

from uuid import UUID

from sqlalchemy import BigInteger, Boolean, CheckConstraint, ForeignKey, Integer, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class UserQuota(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "user_quotas"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_user_quotas_user"),
        CheckConstraint("monthly_character_limit >= 0", name="ck_user_quota_chars"),
        CheckConstraint("monthly_job_limit >= 0", name="ck_user_quota_jobs"),
        CheckConstraint("storage_limit_bytes >= 0", name="ck_user_quota_storage"),
    )

    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    monthly_character_limit: Mapped[int] = mapped_column(BigInteger, nullable=False, default=500000)
    monthly_job_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=1000)
    storage_limit_bytes: Mapped[int] = mapped_column(
        BigInteger,
        nullable=False,
        default=5_000_000_000,
    )
    max_concurrent_jobs: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    is_unlimited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
