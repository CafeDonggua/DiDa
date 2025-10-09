"""timeline TUI 資料轉換快照測試。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from textual.widgets import DataTable, Static

from dida.models.commit import CommitEntry
from dida.models.slot import Slot, SlotStatus
from dida.tui.timeline_view import TimelineApp
from dida.tui.widgets import build_timeline_segments


def _slot(idx: int, status: SlotStatus, commit_id: int | None, minutes_offset: int) -> Slot:
    start = datetime(2024, 1, 1, 1, 0, tzinfo=timezone.utc) + timedelta(minutes=minutes_offset)
    end = start + timedelta(minutes=30)
    return Slot(
        id=idx,
        start_utc=start,
        end_utc=end,
        status=status,
        commit_id=commit_id,
        filled_late=(status is SlotStatus.COMMITTED and commit_id == 2),
    )


def test_build_timeline_segments_returns_status_labels():
    slots = [
        _slot(1, SlotStatus.COMMITTED, 1, 0),
        _slot(2, SlotStatus.MISSED, None, 30),
        _slot(3, SlotStatus.COMMITTED, 2, 60),
        _slot(4, SlotStatus.EMPTY, None, 90),
    ]

    commits = {
        1: CommitEntry(
            id=1,
            created_utc=datetime(2024, 1, 1, 1, 20, tzinfo=timezone.utc),
            title="研究時間槽",
            notes=None,
            duration_min=30,
            links=[],
        ),
        2: CommitEntry(
            id=2,
            created_utc=datetime(2024, 1, 1, 2, 35, tzinfo=timezone.utc),
            title="補登分析",
            notes=None,
            duration_min=30,
            links=[],
        ),
    }

    segments = build_timeline_segments(
        slots=slots,
        commits=commits,
        timezone_name="Asia/Taipei",
    )

    assert len(segments) == 4
    assert segments[0].status is SlotStatus.COMMITTED
    assert "研究時間槽" in segments[0].label
    assert segments[0].status_markup == "[green]已提交[/]"
    assert any("標題：研究時間槽" == line for line in segments[0].detail_lines)
    assert segments[1].status is SlotStatus.MISSED
    assert "逾時" in segments[1].label
    assert segments[1].status_markup == "[red]逾時[/]"
    assert "補登：未進行" in segments[1].detail_lines
    assert segments[2].status is SlotStatus.COMMITTED
    assert "補登" in segments[2].label
    assert segments[2].filled_late is True
    assert "補登：是" in segments[2].detail_lines
    assert segments[3].status is SlotStatus.EMPTY
    assert "休息/未使用" in segments[3].label


@pytest.mark.asyncio
async def test_timeline_tui_renders_colors_and_details():
    slots = [
        _slot(1, SlotStatus.COMMITTED, 1, 0),
        _slot(2, SlotStatus.MISSED, None, 30),
        _slot(3, SlotStatus.EMPTY, None, 60),
    ]
    commits = {
        1: CommitEntry(
            id=1,
            created_utc=datetime(2024, 1, 1, 1, 20, tzinfo=timezone.utc),
            title="研究時間槽",
            notes="整理 API 需求",
            duration_min=30,
            links=[],
        ),
    }
    segments = build_timeline_segments(slots, commits, "Asia/Taipei")

    async with TimelineApp(list(segments)).run_test() as pilot:
        table = pilot.app.query_one(DataTable)
        detail = pilot.app.query_one("#timeline-detail", Static)

        await pilot.pause()

        # 第一列應使用顏色標示狀態
        assert "[green]" in table.get_cell_at((0, 1))

        # 詳細面板預設顯示第一列資訊
        assert "研究時間槽" in str(detail.render())

        # 移動到逾時列後，詳細面板應更新
        table.action_cursor_down()
        await pilot.pause()
        assert "逾時未提交" in str(detail.render())
