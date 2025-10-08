"""slots 子指令。"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

import typer

from dida.cli.utils import load_runtime_config, prepare_logging
from dida.models.slot import SlotStatus
from dida.scheduler.slot_engine import SlotEngine
from dida.utils.time import get_timezone, to_local


app = typer.Typer(help="檢視與調整時間槽狀態。")


def _resolve_date(target: Optional[str], timezone_name: str) -> date:
    if not target:
        return datetime.now(get_timezone(timezone_name)).date()
    return date.fromisoformat(target)


@app.command("list")
def list_slots(  # noqa: D401
    today: bool = typer.Option(True, "--today", help="列出今日槽"),
    date_str: Optional[str] = typer.Option(None, "--date", help="指定日期 (YYYY-MM-DD)"),
    status: Optional[SlotStatus] = typer.Option(None, "--status", help="篩選狀態"),
    config: Optional[str] = typer.Option(None, "--config", "-c", help="指定設定檔"),
) -> None:
    """列出指定日期的時間槽。"""

    runtime_config = load_runtime_config(config)
    prepare_logging(runtime_config)
    engine = SlotEngine(runtime_config)
    timezone_name = runtime_config["timezone"]

    target_date = datetime.now(get_timezone(timezone_name)).date() if today else _resolve_date(date_str, timezone_name)
    slots = engine.ensure_slots_for_day(target_date)

    for slot in slots:
        if status and slot.status is not status:
            continue
        start_local = to_local(slot.start_utc, timezone_name)
        end_local = to_local(slot.end_utc, timezone_name)
        status_text = slot.status.value
        late_mark = "（補登）" if slot.filled_late else ""
        typer.echo(
            f"#{slot.id} {start_local.strftime('%H:%M')}–{end_local.strftime('%H:%M')} [{status_text}] {late_mark}"
        )


@app.command("mark")
def mark_slot(  # noqa: D401
    slot: int = typer.Option(..., "--slot", "-s", help="要標記的槽 ID"),
    status: SlotStatus = typer.Option(..., "--status", help="missed 或 empty"),
    config: Optional[str] = typer.Option(None, "--config", "-c", help="指定設定檔"),
) -> None:
    """手動標記時間槽狀態。"""

    if status not in {SlotStatus.MISSED, SlotStatus.EMPTY}:
        raise typer.BadParameter("僅支援標記為 missed 或 empty")

    runtime_config = load_runtime_config(config)
    prepare_logging(runtime_config)
    engine = SlotEngine(runtime_config)
    engine.slot_repo.set_status(slot, status, commit_id=None, filled_late=False)
    typer.echo(f"已將槽 #{slot} 標記為 {status.value}")
