"""retro-fill 指令。"""

from __future__ import annotations

from datetime import datetime
from typing import List, Optional

import typer
from dateutil import tz

from dida.cli.utils import load_runtime_config, parse_slot_id, prepare_logging
from dida.scheduler.slot_engine import SlotEngine


def register(app: typer.Typer) -> None:
    """註冊 retro-fill 指令。"""

    @app.command("retro-fill")
    def retro_fill_command(  # noqa: D401
        slot: Optional[int] = typer.Option(None, "--slot", "-s", help="要補登的槽 ID"),
        title: str = typer.Option(..., "--title", "-t", help="補登標題"),
        notes: Optional[str] = typer.Option(None, "--notes", "-n", help="補充說明"),
        duration: int = typer.Option(30, "--duration", "-d", help="補登時長（分鐘）"),
        project: List[str] = typer.Option([], "--project", "-p", help="所屬專案，可重複"),
        tags: List[str] = typer.Option([], "--tags", help="標籤，可重複"),
        links: List[str] = typer.Option([], "--links", help="相關連結，可重複"),
        config: Optional[str] = typer.Option(None, "--config", "-c", help="指定設定檔路徑"),
    ) -> None:
        """針對逾時時間槽進行一次補登。"""

        runtime_config = load_runtime_config(config)
        prepare_logging(runtime_config)
        engine = SlotEngine(runtime_config)

        slot_id = parse_slot_id(slot)
        created_at = datetime.now(tz=tz.gettz(runtime_config["timezone"]))

        commit = engine.retro_fill_slot(
            slot_id=slot_id,
            title=title,
            notes=notes,
            duration_minutes=duration,
            links=list(links),
            projects=list(project),
            tags=list(tags),
            created_at=created_at,
        )

        typer.echo(f"已補登槽 #{slot_id} → Commit #{commit.id}（{title}）")
