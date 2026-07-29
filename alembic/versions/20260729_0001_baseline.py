"""Create the Phase 10 production baseline schema.

Revision ID: 20260729_0001
Revises:
Create Date: 2026-07-29
"""
from __future__ import annotations

from alembic import op

from app.db.base import Base
from app.db import model_registry as _model_registry

revision = "20260729_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    Base.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    Base.metadata.drop_all(bind=op.get_bind())
