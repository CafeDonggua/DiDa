"""時間槽相關策略。"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from dida.models.slot import Slot, SlotStatus


def should_mark_missed(slot: Slot, now_utc: datetime, grace_minutes: int) -> bool:
    """判斷是否應標記為 missed。"""
    if slot.status is not SlotStatus.EMPTY:
        return False
    deadline = slot.end_utc + timedelta(minutes=grace_minutes)
    if deadline.tzinfo is None:
        deadline = deadline.replace(tzinfo=timezone.utc)
    if now_utc.tzinfo is None:
        now_utc = now_utc.replace(tzinfo=timezone.utc)
    return now_utc >= deadline


def ensure_commit_duration(slot: Slot, duration_minutes: int) -> None:
    """確保提交時長不超過槽長。"""
    slot_length = int((slot.end_utc - slot.start_utc).total_seconds() // 60)
    if duration_minutes > slot_length:
        raise ValueError("提交時長不可超過時間槽長度")
    if duration_minutes <= 0:
        raise ValueError("提交時長必須為正整數")
