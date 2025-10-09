"""daemon 子指令。"""

from __future__ import annotations

import time
from typing import Optional

import typer

from dida.cli.utils import load_runtime_config, prepare_logging
from dida.scheduler.daemon import DidaDaemon


app = typer.Typer(help="管理 Dida 守護程式。")

_daemon_instance: DidaDaemon | None = None


def _get_daemon(config: dict[str, object]) -> DidaDaemon:
    global _daemon_instance
    if _daemon_instance is None:
        _daemon_instance = DidaDaemon(config)
    return _daemon_instance


def _reset_daemon() -> None:
    global _daemon_instance
    _daemon_instance = None


@app.command()
def start(
    config: Optional[str] = typer.Option(None, "--config", "-c", help="指定設定檔路徑。"),
    block: bool = typer.Option(
        True,
        "--block/--no-block",
        help="是否在前景保持執行（預設會常駐，Ctrl+C 可停止）。",
    ),
) -> None:
    """啟動守護程式。"""
    runtime_config = load_runtime_config(config)
    prepare_logging(runtime_config)
    daemon = _get_daemon(runtime_config)
    daemon.start()
    if not block:
        typer.echo("守護程式已啟動。")
        return

    typer.echo("守護程式已啟動，按 Ctrl+C 停止。")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        typer.echo("收到中斷，正在停止守護程式…")
        daemon.stop()
        typer.echo("守護程式已停止。")


@app.command()
def stop(config: Optional[str] = typer.Option(None, "--config", "-c", help="指定設定檔路徑。")) -> None:
    """停止守護程式。"""
    runtime_config = load_runtime_config(config)
    prepare_logging(runtime_config)
    daemon = _get_daemon(runtime_config)
    daemon.stop()
    typer.echo("守護程式已停止。")
    _reset_daemon()


@app.command()
def status(config: Optional[str] = typer.Option(None, "--config", "-c", help="指定設定檔路徑。")) -> None:
    """查看守護程式狀態。"""
    runtime_config = load_runtime_config(config)
    prepare_logging(runtime_config)
    daemon = _get_daemon(runtime_config)
    typer.echo(f"目前狀態：{daemon.status()}")
