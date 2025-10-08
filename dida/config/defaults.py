"""Dida 預設設定值。"""

from __future__ import annotations

from pathlib import Path


_PROJECT_ROOT = Path(__file__).resolve().parents[2]
_DEFAULT_DATA_DIR = _PROJECT_ROOT / "tmp" / "dida"


def default_config() -> dict[str, str | int | bool]:
    """回傳系統預設設定。"""
    return {
        "work_hours_start": "09:00",
        "work_hours_end": "17:00",
        "slot_minutes": 30,
        "grace_minutes": 5,
        "timezone": "Asia/Taipei",
        "allow_same_day_retro_fill": True,
        "data_directory": str(_DEFAULT_DATA_DIR),
        "database_path": str(_DEFAULT_DATA_DIR / "dida.sqlite"),
        "log_path": str(_DEFAULT_DATA_DIR / "dida.log"),
    }
