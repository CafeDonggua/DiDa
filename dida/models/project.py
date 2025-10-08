"""Project 模型。"""

from __future__ import annotations

from typing import Optional

from sqlmodel import Field

from dida.models.base import DidaBase


class Project(DidaBase, table=True):
    """工作專案。"""

    __tablename__ = "project"

    id: Optional[int] = Field(default=None, primary_key=True)
    display_name: str = Field(index=True, unique=True)
    archived: bool = Field(default=False, nullable=False)
