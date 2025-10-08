"""CLI 共用工具。"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import typer

from dida.config.loader import ConfigError, load_config
from dida.utils.logging import configure_logging


def load_runtime_config(config_path: str | None) -> dict[str, Any]:
    """讀取設定檔，若失敗則輸出錯誤訊息。"""
    path = Path(config_path).expanduser() if config_path else None
    try:
        return load_config(path)
    except ConfigError as exc:
        typer.secho(f"設定載入失敗：{exc}", fg=typer.colors.RED)
        raise typer.Exit(code=1)


def prepare_logging(config: dict[str, Any]) -> None:
    """初始化日誌系統。"""
    log_path = Path(config["log_path"])
    configure_logging(log_path)


def parse_slot_id(slot: int | None) -> int:
    """驗證 slot ID。"""
    if slot is None:
        raise typer.BadParameter("必須指定 --slot")
    if slot <= 0:
        raise typer.BadParameter("slot ID 必須為正整數")
    return slot
