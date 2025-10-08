"""Timeline 的 Textual 視圖。"""

from __future__ import annotations

from typing import Dict, List

from rich.text import Text
from textual.app import App, ComposeResult
from textual.containers import Horizontal
from textual.widgets import DataTable, Footer, Header, Static

from dida.tui.widgets import TimelineSegment


class TimelineApp(App):
    """時間軸 TUI 視圖，提供顏色標示與詳細資訊面板。"""

    CSS = """
    Screen {
        layout: vertical;
    }

    #timeline-body {
        layout: horizontal;
        height: 1fr;
    }

    #timeline-table {
        width: 3fr;
    }

    #timeline-detail {
        width: 2fr;
        border-left: solid $accent;
        padding: 1 2;
        overflow-y: auto;
    }
    """

    def __init__(self, segments: list[TimelineSegment]):
        super().__init__()
        self._segments = segments
        self._row_keys: List[str] = []
        self._segment_map: Dict[str, TimelineSegment] = {}
        self._table: DataTable | None = None
        self._detail: Static | None = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)

        table = DataTable(zebra_stripes=True, id="timeline-table")
        table.add_columns("時間", "狀態", "內容")

        for segment in self._segments:
            duration = f"{segment.start_local.strftime('%H:%M')}–{segment.end_local.strftime('%H:%M')}"
            status_cell = segment.status_markup or segment.status_label
            row_key = str(segment.slot_id)
            self._row_keys.append(row_key)
            self._segment_map[row_key] = segment
            table.add_row(duration, status_cell, segment.label, key=row_key)

        table.cursor_type = "row"
        self._table = table

        detail_panel = Static("選取時間槽以查看詳情（使用方向鍵切換）", id="timeline-detail")
        self._detail = detail_panel
        yield Horizontal(table, detail_panel, id="timeline-body")
        yield Footer()

    def on_mount(self) -> None:
        if self._row_keys:
            first_key = self._row_keys[0]
            self.call_after_refresh(lambda: self._update_detail(first_key))
        if self._table:
            self.call_after_refresh(self._table.focus)

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        """當使用者變更選取時更新詳情面板。"""
        row_identifier = getattr(event.row_key, "value", event.row_key)
        row_key = str(row_identifier)
        self._update_detail(row_key)

    def on_data_table_cell_highlighted(self, event: DataTable.CellHighlighted) -> None:
        """支援不同 Textual 版本的事件名稱。"""
        if hasattr(event, "row_key"):
            row_identifier = getattr(event.row_key, "value", event.row_key)
            row_key = str(row_identifier)
        elif getattr(event, "cell_key", None) is not None and getattr(event.cell_key, "row_key", None):
            row_identifier = getattr(event.cell_key.row_key, "value", event.cell_key.row_key)
            row_key = str(row_identifier)
        else:
            return
        self._update_detail(row_key)

    def _update_detail(self, row_key: str) -> None:
        if not self._detail:
            return
        segment = self._segment_map.get(row_key)
        if segment is None:
            self._detail.update("選取時間槽以查看詳情（使用方向鍵切換）")
            return

        lines: list[str] = [
            f"[bold]槽 #{segment.slot_id}[/]",
            f"時間：{segment.start_local.strftime('%Y-%m-%d %H:%M')}–{segment.end_local.strftime('%H:%M')}",
            f"狀態：{segment.status_markup or segment.status_label}",
        ]
        lines.extend(segment.detail_lines)
        content = "\n".join(lines)
        # Static 會自動處理 Rich markup
        self._detail.update(Text.from_markup(content))
