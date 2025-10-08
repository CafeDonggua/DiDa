"""新增專案與標籤資料表。"""

from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision = "0002_projects_and_tags"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "project",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("display_name", sa.String(length=255), nullable=False, unique=True),
        sa.Column("archived", sa.Boolean, nullable=False, server_default=sa.text("0")),
    )
    op.create_index("ix_project_display_name", "project", ["display_name"], unique=True)

    op.create_table(
        "tag",
        sa.Column("id", sa.Integer, primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False, unique=True),
    )
    op.create_index("ix_tag_name", "tag", ["name"], unique=True)

    op.create_table(
        "commit_project",
        sa.Column("commit_id", sa.Integer, sa.ForeignKey("commit_entry.id"), primary_key=True),
        sa.Column("project_id", sa.Integer, sa.ForeignKey("project.id"), primary_key=True),
    )

    op.create_table(
        "commit_tag",
        sa.Column("commit_id", sa.Integer, sa.ForeignKey("commit_entry.id"), primary_key=True),
        sa.Column("tag_id", sa.Integer, sa.ForeignKey("tag.id"), primary_key=True),
    )


def downgrade() -> None:
    op.drop_table("commit_tag")
    op.drop_table("commit_project")
    op.drop_index("ix_tag_name", table_name="tag")
    op.drop_table("tag")
    op.drop_index("ix_project_display_name", table_name="project")
    op.drop_table("project")
