"""tree 指令。"""

from __future__ import annotations

from datetime import date, datetime
from typing import Optional

import typer

from dida.cli.utils import load_runtime_config, prepare_logging
from dida.storage.repositories import CommitRepository
from dida.tui.tree_view import TreeApp
from dida.tui.widgets import ProjectCommitRecord, build_project_tree, render_project_tree_plain
from dida.utils.time import get_timezone, to_local


def _resolve_since(since: Optional[str]) -> Optional[date]:
    return date.fromisoformat(since) if since else None


def register(app: typer.Typer) -> None:
    """註冊 tree 指令。"""

    @app.command("tree")
    def tree_command(  # noqa: D401
        since: Optional[str] = typer.Option(None, "--since", help="起始日期 (YYYY-MM-DD)"),
        project: Optional[str] = typer.Option(None, "--project", help="僅顯示單一專案"),
        tui: bool = typer.Option(False, "--tui", help="使用 TUI 呈現"),
        config: Optional[str] = typer.Option(None, "--config", "-c", help="指定設定檔"),
    ) -> None:
        """顯示專案→日期→提交的樹狀概覽。"""

        runtime_config = load_runtime_config(config)
        prepare_logging(runtime_config)
        timezone_name = runtime_config["timezone"]

        repo = CommitRepository(runtime_config["database_path"])
        entries = repo.list_project_commits(project_filter=project)
        commit_ids = {commit.id for _, commit in entries if commit.id is not None}
        tag_map = repo.list_tags_for_commits(commit_ids)

        since_date = _resolve_since(since)
        records: list[ProjectCommitRecord] = []
        for project_name, commit in entries:
            local_dt = to_local(commit.created_utc, timezone_name)
            commit_date = local_dt.date()
            if since_date and commit_date < since_date:
                continue
            records.append(
                ProjectCommitRecord(
                    project=project_name,
                    commit_date=commit_date,
                    commit_title=commit.title,
                    duration_min=commit.duration_min,
                    tags=tag_map.get(commit.id, []),
                )
            )

        tree_nodes = build_project_tree(records)
        if tui:
            TreeApp(tree_nodes).run()
        else:
            typer.echo(render_project_tree_plain(tree_nodes))
