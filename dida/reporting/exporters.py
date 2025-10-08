"""報表匯出格式解析。"""

from __future__ import annotations

from typing import Callable

from dida.reporting.aggregator import DailyReport
from dida.reporting.csv import render_daily_report as render_csv
from dida.reporting.markdown import render_daily_report as render_markdown

Exporter = Callable[[DailyReport], str]

_EXPORTERS: dict[str, tuple[str, Exporter]] = {
    "md": ("md", render_markdown),
    "markdown": ("md", render_markdown),
    "csv": ("csv", render_csv),
}


def available_formats() -> list[str]:
    """列出支援的輸出格式名稱。"""
    return sorted(set(_EXPORTERS.keys()))


def normalize_format_list(raw: list[str]) -> list[str]:
    """解析使用者輸入，支援逗號分隔與重複參數。"""
    normalized: list[str] = []
    for item in raw:
        for part in item.split(","):
            name = part.strip().lower()
            if name:
                normalized.append(name)
    seen: set[str] = set()
    unique: list[str] = []
    for name in normalized:
        if name not in seen:
            seen.add(name)
            unique.append(name)
    return unique


def resolve_formats(names: list[str]) -> list[tuple[str, str, Exporter]]:
    """將格式名稱轉換為（key, suffix, renderer）。"""
    if not names:
        return []

    resolved: list[tuple[str, str, Exporter]] = []
    seen: set[str] = set()
    for name in names:
        key = name.lower()
        if key in seen:
            continue
        if key not in _EXPORTERS:
            supported = ", ".join(sorted(_EXPORTERS.keys()))
            raise ValueError(f"不支援的匯出格式：{name}（支援：{supported}）")
        suffix, renderer = _EXPORTERS[key]
        resolved.append((key, suffix, renderer))
        seen.add(key)
    return resolved

