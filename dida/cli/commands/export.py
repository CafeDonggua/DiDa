"""export 指令。"""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path
from typing import List, Optional

import typer

from dida.cli.utils import load_runtime_config, prepare_logging
from dida.reporting.aggregator import ReportAggregator
from dida.reporting.exporters import normalize_format_list, resolve_formats


def _parse_date(value: Optional[str], option_name: str) -> date:
    if value is None:
        raise typer.BadParameter(f"必須指定 --{option_name}")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:  # pragma: no cover - 解析錯誤時提示
        raise typer.BadParameter(f"--{option_name} 格式需為 YYYY-MM-DD") from exc


def register(app: typer.Typer) -> None:
    """註冊 export 指令。"""

    @app.command("export")
    def export_command(  # noqa: D401
        start: Optional[str] = typer.Option(None, "--start", help="匯出範圍起始日期 (YYYY-MM-DD)"),
        end: Optional[str] = typer.Option(None, "--end", help="匯出範圍終止日期 (YYYY-MM-DD)"),
        formats: List[str] = typer.Option(
            ["md"],
            "--format",
            "-f",
            help="匯出格式（md、csv），可重複或逗號分隔，預設為 md",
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
        """批次匯出指定日期範圍的報表。"""

        runtime_config = load_runtime_config(config)
        prepare_logging(runtime_config)

        start_date = _parse_date(start, "start")
        end_date = date.fromisoformat(end) if end else start_date
        if end_date < start_date:
            raise typer.BadParameter("結束日期不可早於開始日期")

        normalized_formats = normalize_format_list(formats)
        if not normalized_formats:
            normalized_formats = ["md"]

        try:
            exporters = resolve_formats(normalized_formats)
        except ValueError as exc:  # pragma: no cover
            typer.secho(str(exc), fg=typer.colors.RED)
            raise typer.Exit(code=1) from exc

        aggregator = ReportAggregator(runtime_config)
        exported_paths: list[Path] = []
        skipped_dates: list[date] = []

        current_date = start_date
        while current_date <= end_date:
            report = aggregator.build_daily_report(current_date)
            if report.total_slots == 0:
                skipped_dates.append(current_date)
                current_date += timedelta(days=1)
                continue

            for _, suffix, renderer in exporters:
                content = renderer(report)
                path = aggregator.build_export_path(current_date, suffix, output)
                path.write_text(content, encoding="utf-8")
                exported_paths.append(path)
            current_date += timedelta(days=1)

        if exported_paths:
            typer.secho(f"已匯出 {len(exported_paths)} 個檔案：", fg=typer.colors.GREEN)
            for path in exported_paths:
                typer.echo(f"- {path}")
        else:
            typer.secho("找不到可匯出的日結算資料。", fg=typer.colors.YELLOW)

        if skipped_dates:
            skipped_text = ", ".join(d.isoformat() for d in skipped_dates)
            typer.secho(f"以下日期無資料而略過：{skipped_text}", fg=typer.colors.BLUE)

