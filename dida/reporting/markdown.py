"""Markdown 報表輸出。"""

from __future__ import annotations

from typing import Iterable

from dida.models.slot import SlotStatus
from dida.reporting.aggregator import DailyReport, Highlight, SummaryRow


def _render_summary_section(title: str, rows: Iterable[SummaryRow]) -> list[str]:
    lines = [f"## {title}"]
    rows_list = list(rows)
    if not rows_list:
        lines.append("- （無資料）")
        return lines
    for row in rows_list:
        lines.append(f"- {row.name}：{row.minutes} 分鐘")
    return lines


def _format_highlight(highlight: Highlight) -> list[str]:
    projects = "、".join(highlight.projects) if highlight.projects else "未分類"
    tags = "、".join(f"#{tag}" for tag in highlight.tags)
    meta_parts = [
        highlight.created_local.strftime("%H:%M"),
        f"{highlight.duration_min} 分鐘",
        f"專案：{projects}",
    ]
    if tags:
        meta_parts.append(f"標籤：{tags}")
    if highlight.filled_late:
        meta_parts.append("補登")
    meta_text = "｜".join(meta_parts)

    lines = [f"- **{highlight.title}**（{meta_text}）"]
    if highlight.notes:
        lines.append(f"  - 備註：{highlight.notes}")
    return lines


def render_daily_report(report: DailyReport) -> str:
    """輸出單日報表為 Markdown 字串。"""
    lines: list[str] = [
        f"# {report.date.isoformat()} 日結算報告",
        "",
        f"- 時區：{report.timezone}",
        f"- 總槽數：{report.total_slots}",
        f"- 完成槽數：{report.status_counts[SlotStatus.COMMITTED]}",
        f"- 逾時槽數：{report.status_counts[SlotStatus.MISSED]}",
        f"- 補登槽數：{report.filled_late_count}",
        f"- 總投入時間：{report.total_logged_minutes} 分鐘",
        "",
    ]

    lines.extend(_render_summary_section("專案統計", report.project_totals))
    lines.append("")
    lines.extend(_render_summary_section("標籤統計", report.tag_totals))
    lines.append("")

    lines.append("## 今日紀要")
    if report.highlights:
        for highlight in report.highlights:
            lines.extend(_format_highlight(highlight))
    else:
        lines.append("- （今日無提交）")

    lines.append("")
    if report.missed_slot_ids:
        ids = "、".join(f"#{slot_id}" for slot_id in report.missed_slot_ids)
        lines.append(f"> 提醒：仍有逾時槽可補登：{ids}")

    return "\n".join(lines).rstrip() + "\n"

