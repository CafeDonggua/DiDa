"""資料庫連線與 Session 工廠。"""

from __future__ import annotations

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from sqlmodel import Session, SQLModel, create_engine

# 匯入模型以註冊 metadata
from dida.models import commit  # noqa: F401
from dida.models import project  # noqa: F401
from dida.models import relations  # noqa: F401
from dida.models import slot  # noqa: F401
from dida.models import tag  # noqa: F401


_ENGINE_CACHE: dict[str, tuple] = {}


def get_engine(database_path: Path, echo: bool = False):
    """取得或建立 SQLModel engine。"""
    key = str(database_path)
    if key in _ENGINE_CACHE:
        return _ENGINE_CACHE[key][0]

    database_path.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(f"sqlite:///{database_path}", echo=echo, future=True)
    _ENGINE_CACHE[key] = (engine, echo)
    return engine


@contextmanager
def session_scope(database_path: Path, echo: bool = False) -> Iterator[Session]:
    """提供自動提交/回滾的 session 範疇。"""
    engine = get_engine(database_path, echo=echo)
    session = Session(engine, expire_on_commit=False)
    try:
        yield session
        session.commit()
    except Exception:  # pragma: no cover
        session.rollback()
        raise
    finally:
        session.close()


def init_db(database_path: Path) -> None:
    """建立資料表（供測試或開發初期使用）。"""
    engine = get_engine(database_path)
    SQLModel.metadata.create_all(engine)
