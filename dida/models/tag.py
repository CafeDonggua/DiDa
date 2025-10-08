"""Tag 模型。"""

from __future__ import annotations

from typing import Optional

from sqlmodel import Field

from dida.models.base import DidaBase


class Tag(DidaBase, table=True):
    """提交標籤。"""

    __tablename__ = "tag"

    id: Optional[int] = Field(default=None, primary_key=True)
    name: str = Field(index=True, unique=True)
