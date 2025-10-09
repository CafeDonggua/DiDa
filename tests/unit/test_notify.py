"""通知工具函式測試。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from dida.models.slot import Slot, SlotStatus
from dida.notify.base import format_backlog_summary, format_pending_slots


def _slot(slot_id: int, status: SlotStatus, start: datetime) -> Slot:
    return Slot(
        id=slot_id,
        start_utc=start,
        end_utc=start + timedelta(minutes=30),
        status=status,
        commit_id=None,
        filled_late=False,
    )


def test_format_pending_slots_lists_slots_per_status():
    slots = [
        _slot(1, SlotStatus.EMPTY, datetime(2024, 1, 1, 1, 0, tzinfo=timezone.utc)),
        _slot(2, SlotStatus.MISSED, datetime(2024, 1, 1, 2, 0, tzinfo=timezone.utc)),
    ]

    message = format_pending_slots(slots, "Asia/Taipei")

    assert "待補時段清單" in message
    assert "空槽" in message
    assert "逾時" in message


def test_format_backlog_summary_provides_counts():
    assert "尚有 3 個時間槽" in format_backlog_summary(3)
    assert "已完成" in format_backlog_summary(0)
