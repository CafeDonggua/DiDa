"""Alembic 自動產生版本檔模板。"""

from __future__ import annotations

from alembic import op  # noqa: F401
import sqlalchemy as sa  # noqa: F401
from sqlmodel import SQLModel  # noqa: F401

${imports if imports else ""}

revision = ${repr(revision)}
down_revision = ${repr(down_revision)}
branch_labels = ${repr(branch_labels)}
depends_on = ${repr(depends_on)}


def upgrade() -> None:
    """向上遷移。"""
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    """回滾遷移。"""
    ${downgrades if downgrades else "pass"}
