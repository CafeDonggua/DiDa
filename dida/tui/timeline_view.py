"""Timeline 的 Textual 視圖。"""

from __future__ import annotations

from textual.app import App, ComposeResult
from textual.widgets import DataTable, Footer, Header

from dida.models.slot import SlotStatus
from dida.tui.widgets import TimelineSegment


class TimelineApp(App):
    """簡化版時間軸 TUI。"""

    CSS = """
    Screen {
        layout: vertical;
    }
    """

    def __init__(self, segments: list[TimelineSegment]):
        super().__init__()
        self._segments = segments

    def compose(self) -> ComposeResult:
        yield Header(show_clock=True)
        table = DataTable(zebra_stripes=True)
        table.add_columns("時間", "狀態", "內容")
        for segment in self._segments:
            duration = f"{segment.start_local.strftime('%H:%M')}–{segment.end_local.strftime('%H:%M')}"
            status_text = {
                SlotStatus.COMMITTED: "已提交",
                SlotStatus.MISSED: "逾時",
                SlotStatus.EMPTY: "空槽",
            }[segment.status]
            label = segment.label
            table.add_row(duration, status_text, label)
        table.cursor_type = "row"
        table.focus()
        yield table
        yield Footer()
