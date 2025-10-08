"""初始資料表建立。"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

from dida.models.slot import SlotStatus

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "commit_entry",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("created_utc", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("notes", sa.Text, nullable=True),
        sa.Column("duration_min", sa.Integer, nullable=False),
        sa.Column("filled_from_slot", sa.Integer, nullable=True),
        sa.Column("links", sa.JSON, nullable=False, server_default=sa.text("'[]'")),
    )

    op.create_table(
        "slot",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("start_utc", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column("end_utc", sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column(
            "status",
            sa.Enum(SlotStatus, name="slotstatus"),
            nullable=False,
            server_default=SlotStatus.EMPTY.value,
        ),
        sa.Column("commit_id", sa.Integer, sa.ForeignKey("commit_entry.id"), nullable=True),
        sa.Column("filled_late", sa.Boolean, nullable=False, server_default=sa.text("0")),
    )


def downgrade() -> None:
    op.drop_table("slot")
    op.drop_table("commit_entry")
    op.execute("DROP TYPE IF EXISTS slotstatus")
