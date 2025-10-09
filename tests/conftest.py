"""Pytest 共用設定與 fixture。"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from dida.config.defaults import default_config


@pytest.fixture(scope="session")
def project_root() -> Path:
    """回傳專案根目錄路徑。"""
    return ROOT


@pytest.fixture(scope="session", autouse=True)
def _configure_locale() -> None:
    """為測試統一設定地區與時區環境變數。"""
    os.environ.setdefault("LC_ALL", "zh_TW.UTF-8")
    os.environ.setdefault("LANG", "zh_TW.UTF-8")
    os.environ.setdefault("TZ", "Asia/Taipei")


@pytest.fixture()
def temp_db_path(tmp_path: Path) -> Iterator[Path]:
    """提供臨時 SQLite 資料庫檔案路徑。"""
    path = tmp_path / "dida.sqlite"
    yield path
    if path.exists():
        path.unlink()


@pytest.fixture()
def config_overrides() -> dict[str, Any]:
    """測試用設定覆寫，含本機儲存路徑與時區。"""
    return {
        "work_hours_start": "09:00",
        "work_hours_end": "17:00",
        "slot_minutes": 30,
        "grace_minutes": 5,
        "timezone": "Asia/Taipei",
    }


@pytest.fixture()
def base_config(temp_db_path: Path, config_overrides: dict[str, Any]) -> dict[str, Any]:
    """回傳結合預設值與測試覆寫的設定。"""
    config = default_config()
    config.update(config_overrides)
    config["data_directory"] = str(temp_db_path.parent)
    config["database_path"] = str(temp_db_path)
    config["log_path"] = str(temp_db_path.parent / "dida.log")
    return config.copy()
