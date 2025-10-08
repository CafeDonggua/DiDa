"""close-day 指令。"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import List, Optional

import typer

from dida.cli.utils import load_runtime_config, prepare_logging
from dida.models.slot import SlotStatus
from dida.reporting.aggregator import DailyReport, ReportAggregator, SummaryRow
from dida.reporting.exporters import normalize_format_list, resolve_formats
from dida.utils.time import get_timezone


def _resolve_date(date_str: Optional[str], timezone_name: str) -> date:
    if date_str:
        return date.fromisoformat(date_str)
    zone = get_timezone(timezone_name)
    return datetime.now(zone).date()


def _format_id_list(ids: list[int], limit: int = 5) -> str:
    if not ids:
        return ""
    display = ", ".join(f"#{slot_id}" for slot_id in ids[:limit])
    if len(ids) > limit:
        display += f" …（共 {len(ids)} 個）"
    return display


def _render_summary_block(title: str, rows: list[SummaryRow]) -> list[str]:
    lines = [f"{title}："]
    if not rows:
        lines.append("  - （無資料）")
        return lines
    for row in rows:
        lines.append(f"  - {row.name}：{row.minutes} 分")
    return lines


def _render_highlights(report: DailyReport) -> list[str]:
    lines = ["紀要："]
    if not report.highlights:
        lines.append("  - （今日無提交）")
        return lines

    for highlight in report.highlights:
        projects = "、".join(highlight.projects) if highlight.projects else "未分類"
        tags = "、".join(f"#{tag}" for tag in highlight.tags)
        meta_parts = [
            highlight.created_local.strftime("%H:%M"),
            f"{highlight.duration_min} 分",
            f"專案：{projects}",
        ]
        if tags:
            meta_parts.append(f"標籤：{tags}")
        if highlight.filled_late:
            meta_parts.append("補登")
        meta_text = "｜".join(meta_parts)
        lines.append(f"  - {highlight.title}｜{meta_text}")
        if highlight.notes:
            lines.append(f"    備註：{highlight.notes}")
    return lines


def register(app: typer.Typer) -> None:
    """註冊 close-day 指令。"""

    @app.command("close-day")
    def close_day_command(  # noqa: D401
        date_str: Optional[str] = typer.Option(None, "--date", "-d", help="指定要結算的日期 (YYYY-MM-DD)"),
        export: List[str] = typer.Option(
            [],
            "--export",
            "-e",
            help="匯出格式（md、csv），可重複或使用逗號分隔",
        ),
        output: Optional[Path] = typer.Option(
            None,
            "--output",
            "-o",
            file_okay=False,
            help="指定匯出目錄（預設為資料目錄下的 reports/）",
        ),
        config: Optional[str] = typer.Option(None, "--config", "-c", help="指定設定檔"),
    ) -> None:
        """結算指定日期並輸出報表。"""

        runtime_config = load_runtime_config(config)
        prepare_logging(runtime_config)

        timezone_name = runtime_config["timezone"]
        target_date = _resolve_date(date_str, timezone_name)

        aggregator = ReportAggregator(runtime_config)
        report = aggregator.build_daily_report(target_date)

        if report.total_slots == 0:
            typer.secho("找不到指定日期的資料，請確認日期或先產生時間槽。", fg=typer.colors.RED)
            raise typer.Exit(code=1)

        typer.secho(f"日期：{report.date.isoformat()}（時區：{report.timezone}）", bold=True)
        typer.echo(f"總時間槽：{report.total_slots}")
        typer.echo(
            f"完成：{report.status_counts[SlotStatus.COMMITTED]} | "
            f"逾時：{report.status_counts[SlotStatus.MISSED]} | "
            f"補登：{report.filled_late_count}"
        )
        typer.echo(f"總投入時間：{report.total_logged_minutes} 分鐘")
        typer.echo("")

        if report.missed_slot_ids:
            typer.secho(
                f"提醒：共有 {len(report.missed_slot_ids)} 個逾時槽可補登（{_format_id_list(report.missed_slot_ids)}）",
                fg=typer.colors.YELLOW,
            )
        if report.empty_slot_ids:
            typer.secho(
                f"提示：{len(report.empty_slot_ids)} 個槽仍為 empty 狀態（{_format_id_list(report.empty_slot_ids)}）",
                fg=typer.colors.BLUE,
            )
        if report.missed_slot_ids or report.empty_slot_ids:
            typer.echo("")

        for line in _render_summary_block("專案統計", report.project_totals):
            typer.echo(line)
        typer.echo("")
        for line in _render_summary_block("標籤統計", report.tag_totals):
            typer.echo(line)
        typer.echo("")
        for line in _render_highlights(report):
            typer.echo(line)

        normalized_formats = normalize_format_list(export)
        if normalized_formats:
            try:
                exporters = resolve_formats(normalized_formats)
            except ValueError as exc:  # pragma: no cover - user輸入錯誤
                typer.secho(str(exc), fg=typer.colors.RED)
                raise typer.Exit(code=1) from exc

            exported_paths: list[Path] = []
            for _, suffix, renderer in exporters:
                content = renderer(report)
                path = aggregator.build_export_path(target_date, suffix, output)
                path.write_text(content, encoding="utf-8")
                exported_paths.append(path)

            typer.echo("")
            typer.secho("匯出完成：", fg=typer.colors.GREEN)
            for path in exported_paths:
                typer.echo(f"- {path}")
