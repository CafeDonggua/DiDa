"""Commit 模型。"""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from sqlalchemy import Column, JSON
from sqlmodel import Field

from dida.models.base import DidaBase


class CommitEntry(DidaBase, table=True):
    """一次工作提交紀錄。"""

    __tablename__ = "commit_entry"

    id: Optional[int] = Field(default=None, primary_key=True)
    created_utc: datetime = Field(index=True)
    title: str = Field(min_length=1, max_length=255)
    notes: Optional[str] = Field(default=None)
    duration_min: int = Field(gt=0)
    filled_from_slot: Optional[int] = Field(default=None)
    links: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False, default=list))
