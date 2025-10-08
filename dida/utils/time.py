"""時間與時區工具。"""

from __future__ import annotations

from datetime import datetime, time, timedelta, timezone
from typing import Iterable, NamedTuple

from dateutil import tz


class WorkWindow(NamedTuple):
    start: time
    end: time


def get_timezone(name: str) -> tz.tzinfo:
    """依名稱取得時區資訊。"""
    zone = tz.gettz(name)
    if zone is None:
        raise ValueError(f"找不到時區：{name}")
    return zone


def now_utc() -> datetime:
    """取得目前 UTC 時間。"""
    return datetime.now(timezone.utc)


def to_local(dt: datetime, zone_name: str) -> datetime:
    """將 UTC 時間轉成本地時區。"""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(get_timezone(zone_name))


def to_utc(dt: datetime, zone_name: str) -> datetime:
    """將本地時間轉為 UTC。"""
    local_zone = get_timezone(zone_name)
    local_dt = dt.replace(tzinfo=local_zone)
    return local_dt.astimezone(timezone.utc)


def parse_work_window(start: str, end: str) -> WorkWindow:
    """將字串型工作時段解析為 time 物件。"""
    start_time = time.fromisoformat(start)
    end_time = time.fromisoformat(end)
    if start_time == end_time:
        raise ValueError("工作時段起訖不可相同")
    return WorkWindow(start_time, end_time)


def iter_slots(
    day_start: datetime,
    slot_minutes: int,
    count: int,
) -> Iterable[tuple[datetime, datetime]]:
    """從指定起點依 slot_minutes 產生 count 個槽時間範圍。"""
    delta = timedelta(minutes=slot_minutes)
    current = day_start
    for _ in range(count):
        yield current, current + delta
        current += delta
