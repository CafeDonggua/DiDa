"""SQLModel 基底設定。"""

from __future__ import annotations

from datetime import datetime

from sqlmodel import Field, SQLModel


class TimestampMixin(SQLModel):
    """共用時間戳欄位。"""

    created_at: datetime | None = Field(default=None, nullable=True)
    updated_at: datetime | None = Field(default=None, nullable=True)


class DidaBase(SQLModel):
    """所有模型共用的 Base。"""

    __tablename__: str | None = None
