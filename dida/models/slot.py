"""Slot 模型與狀態列舉。"""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Optional

from sqlalchemy import Column, Enum as SAEnum
from sqlmodel import Field

from dida.models.base import DidaBase


class SlotStatus(str, Enum):
    """槽狀態。"""

    EMPTY = "empty"
    COMMITTED = "committed"
    MISSED = "missed"


class Slot(DidaBase, table=True):
    """固定時間槽紀錄。"""

    __tablename__ = "slot"

    id: Optional[int] = Field(default=None, primary_key=True)
    start_utc: datetime = Field(index=True)
    end_utc: datetime = Field(index=True)
    status: SlotStatus = Field(
        default=SlotStatus.EMPTY,
        sa_column=Column(SAEnum(SlotStatus), nullable=False, default=SlotStatus.EMPTY),
    )
    commit_id: Optional[int] = Field(default=None, foreign_key="commit_entry.id")
    filled_late: bool = Field(default=False, nullable=False)
