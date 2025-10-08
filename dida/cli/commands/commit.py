"""commit 指令註冊。"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

import typer

from dida.cli.utils import load_runtime_config, parse_slot_id, prepare_logging
from dida.scheduler.slot_engine import SlotEngine
from dida.utils.time import to_local


def register(app: typer.Typer) -> None:
    """在主 Typer 應用註冊 commit 指令。"""

    @app.command("commit")
    def commit_command(
        title: str = typer.Option(..., "--title", "-t", help="提交標題"),
        notes: Optional[str] = typer.Option(None, "--notes", "-n", help="補充說明"),
        slot: Optional[int] = typer.Option(None, "--slot", "-s", help="要提交的槽 ID"),
        duration: Optional[int] = typer.Option(None, "--duration", "-d", help="提交時長（分鐘）"),
        project: List[str] = typer.Option([], "--project", "-p", help="所屬專案，可重複"),
        tags: List[str] = typer.Option([], "--tags", help="標籤，可重複"),
        links: List[str] = typer.Option([], "--links", help="相關連結，可重複"),
        config: Optional[str] = typer.Option(None, "--config", "-c", help="指定設定檔路徑"),
    ) -> None:
        """對指定時間槽提交紀錄。"""
        runtime_config = load_runtime_config(config)
        prepare_logging(runtime_config)

        engine = SlotEngine(runtime_config)
        slot_id = parse_slot_id(slot)
        slot_obj = engine.get_slot(slot_id)

        effective_duration = duration
        if effective_duration is None:
            effective_duration = int((slot_obj.end_utc - slot_obj.start_utc).total_seconds() // 60)

        commit_entry = engine.record_commit(
            slot_id=slot_id,
            title=title,
            notes=notes,
            duration_minutes=effective_duration,
            links=list(links),
            projects=list(project),
            tags=list(tags),
            created_at=datetime.now(),
        )

        local_start = to_local(slot_obj.start_utc, runtime_config["timezone"])
        typer.echo(
            f"已提交：{local_start.strftime('%Y-%m-%d %H:%M')} → Commit #{commit_entry.id}（{title}）",
        )
