"""timeline 指令。"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

import typer

from dida.cli.utils import load_runtime_config, prepare_logging
from dida.scheduler.slot_engine import SlotEngine
from dida.storage.repositories import CommitRepository
from dida.tui.timeline_view import TimelineApp
from dida.tui.widgets import build_timeline_segments, render_timeline_plain
from dida.utils.time import get_timezone


def _resolve_date(today: bool, date_str: Optional[str], timezone_name: str) -> date:
    if today or not date_str:
        return datetime.now(get_timezone(timezone_name)).date()
    return date.fromisoformat(date_str)


def register(app: typer.Typer) -> None:
    """註冊 timeline 指令。"""

    @app.command("timeline")
    def timeline_command(  # noqa: D401
        today: bool = typer.Option(True, "--today", help="顯示今日時間軸"),
        date_str: Optional[str] = typer.Option(None, "--date", help="指定日期"),
        tui: bool = typer.Option(False, "--tui", help="使用 TUI 呈現"),
        config: Optional[str] = typer.Option(None, "--config", "-c", help="指定設定檔"),
    ) -> None:
        """檢視時間軸。"""

        runtime_config = load_runtime_config(config)
        prepare_logging(runtime_config)
        engine = SlotEngine(runtime_config)
        timezone_name = runtime_config["timezone"]

        target_date = _resolve_date(today, date_str, timezone_name)
        slots = engine.ensure_slots_for_day(target_date)

        commit_ids = {slot.commit_id for slot in slots if slot.commit_id}
        commit_repo = CommitRepository(engine.database_path)
        commits = commit_repo.get_many(commit_ids)
        project_map = commit_repo.list_projects_for_commits(commit_ids)
        tag_map = commit_repo.list_tags_for_commits(commit_ids)

        segments = build_timeline_segments(
            slots,
            commits,
            timezone_name,
            project_map=project_map,
            tag_map=tag_map,
        )

        if tui:
            TimelineApp(list(segments)).run()
        else:
            typer.echo(render_timeline_plain(segments))
