"""CSV 報表輸出。"""

from __future__ import annotations

import csv
from io import StringIO

from dida.models.slot import SlotStatus
from dida.reporting.aggregator import DailyReport


def render_daily_report(report: DailyReport) -> str:
    """輸出單日報表為 CSV 字串。"""
    buffer = StringIO()
    writer = csv.writer(buffer)

    writer.writerow(["分類", "名稱", "數值", "備註"])
    writer.writerow(["基本資訊", "日期", report.date.isoformat(), ""])
    writer.writerow(["基本資訊", "時區", report.timezone, ""])
    writer.writerow(["統計", "總槽數", report.total_slots, ""])
    writer.writerow(["統計", "完成槽數", report.status_counts[SlotStatus.COMMITTED], ""])
    writer.writerow(["統計", "逾時槽數", report.status_counts[SlotStatus.MISSED], ""])
    writer.writerow(["統計", "補登槽數", report.filled_late_count, ""])
    writer.writerow(["統計", "總投入分鐘", report.total_logged_minutes, ""])

    for row in report.project_totals:
        writer.writerow(["專案", row.name, row.minutes, "分鐘"])

    for row in report.tag_totals:
        writer.writerow(["標籤", row.name, row.minutes, "分鐘"])

    for highlight in report.highlights:
        projects = "、".join(highlight.projects) if highlight.projects else "未分類"
        tags = "、".join(highlight.tags)
        note_parts = [
            highlight.created_local.strftime("%H:%M"),
            f"專案：{projects}",
        ]
        if tags:
            note_parts.append(f"標籤：{tags}")
        if highlight.filled_late:
            note_parts.append("補登")
        if highlight.notes:
            note_parts.append(f"備註：{highlight.notes}")
        writer.writerow(
            [
                "紀要",
                highlight.title,
                highlight.duration_min,
                "｜".join(note_parts),
            ]
        )

    return buffer.getvalue()

