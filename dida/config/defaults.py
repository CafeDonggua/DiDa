"""Dida 預設設定值。"""

from __future__ import annotations

from pathlib import Path


def default_config() -> dict[str, str | int | bool]:
    """回傳系統預設設定。"""
    return {
        "work_hours_start": "09:00",
        "work_hours_end": "17:00",
        "slot_minutes": 30,
        "grace_minutes": 5,
        "timezone": "Asia/Taipei",
        "allow_same_day_retro_fill": True,
        "data_directory": str(Path.home() / ".dida"),
        "database_path": str(Path.home() / ".dida" / "dida.sqlite"),
        "log_path": str(Path.home() / ".dida" / "dida.log"),
    }
