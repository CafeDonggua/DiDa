"""多對多關聯表定義。"""

from __future__ import annotations

from typing import Optional

from sqlmodel import Field, SQLModel


class CommitProjectLink(SQLModel, table=True):
    """Commit 與 Project 的連結。"""

    __tablename__ = "commit_project"

    commit_id: Optional[int] = Field(default=None, foreign_key="commit_entry.id", primary_key=True)
    project_id: Optional[int] = Field(default=None, foreign_key="project.id", primary_key=True)


class CommitTagLink(SQLModel, table=True):
    """Commit 與 Tag 的連結。"""

    __tablename__ = "commit_tag"

    commit_id: Optional[int] = Field(default=None, foreign_key="commit_entry.id", primary_key=True)
    tag_id: Optional[int] = Field(default=None, foreign_key="tag.id", primary_key=True)
