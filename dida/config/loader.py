"""設定載入與驗證。"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import tomllib

from dida.config.defaults import default_config


class ConfigError(RuntimeError):
    """設定載入異常。"""


def _merge_env_overrides(config: dict[str, Any]) -> dict[str, Any]:
    """套用環境變數覆寫（前綴 DIDA_）。"""
    merged = dict(config)
    prefix = "DIDA_"
    for key, value in os.environ.items():
        if key.startswith(prefix):
            name = key.removeprefix(prefix).lower()
            merged[name] = value
    return merged


def load_config(path: Path | None = None) -> dict[str, Any]:
    """載入設定檔，套用預設與環境覆寫。"""
    base = default_config()
    config_path = path or Path(base["data_directory"]) / "dida.toml"
    if config_path.exists():
        try:
            with config_path.open("rb") as fp:
                file_config = tomllib.load(fp)
        except (OSError, tomllib.TOMLDecodeError) as exc:
            raise ConfigError(f"讀取設定檔失敗：{exc}") from exc
        base.update({k: v for k, v in file_config.items() if v is not None})
    merged = _merge_env_overrides(base)
    _validate_config(merged)
    return merged


def save_config(config: dict[str, Any], path: Path) -> None:
    """儲存設定值至指定路徑。"""
    import tomli_w

    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as fp:
        tomli_w.dump(config, fp)


def _validate_config(config: dict[str, Any]) -> None:
    """檢驗設定值是否合理。"""
    try:
        slot_minutes = int(config["slot_minutes"])
        grace_minutes = int(config["grace_minutes"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ConfigError("槽長與寬限必須為整數") from exc
    if slot_minutes <= 0:
        raise ConfigError("slot_minutes 必須大於 0")
    if grace_minutes < 0:
        raise ConfigError("grace_minutes 不可為負數")
    for key in ("work_hours_start", "work_hours_end", "timezone"):
        if not config.get(key):
            raise ConfigError(f"{key} 不得為空值")
