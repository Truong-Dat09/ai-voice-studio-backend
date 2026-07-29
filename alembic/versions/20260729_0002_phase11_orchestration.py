"""Phase 11 durable job orchestration fields.

Revision ID: 20260729_0002
Revises: 20260729_0001
Create Date: 2026-07-29
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20260729_0002"
down_revision: str | None = "20260729_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("jobs") as batch_op:
        batch_op.add_column(
            sa.Column("priority", sa.Integer(), nullable=False, server_default="50")
        )
        batch_op.add_column(sa.Column("scheduled_for", sa.DateTime(timezone=True), nullable=True))
        batch_op.add_column(
            sa.Column("max_attempts", sa.Integer(), nullable=False, server_default="3")
        )
        batch_op.create_check_constraint(
            "ck_jobs_priority_range", "priority >= 0 AND priority <= 100"
        )
        batch_op.create_check_constraint(
            "ck_jobs_max_attempts_range", "max_attempts >= 1 AND max_attempts <= 11"
        )
        batch_op.create_index("ix_jobs_priority", ["priority"], unique=False)
        batch_op.create_index("ix_jobs_scheduled_for", ["scheduled_for"], unique=False)


def downgrade() -> None:
    with op.batch_alter_table("jobs") as batch_op:
        batch_op.drop_index("ix_jobs_scheduled_for")
        batch_op.drop_index("ix_jobs_priority")
        batch_op.drop_constraint("ck_jobs_max_attempts_range", type_="check")
        batch_op.drop_constraint("ck_jobs_priority_range", type_="check")
        batch_op.drop_column("max_attempts")
        batch_op.drop_column("scheduled_for")
        batch_op.drop_column("priority")
