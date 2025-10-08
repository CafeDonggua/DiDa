"""時間與時區工具。"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone
from typing import Iterable, NamedTuple

from dateutil import tz


class WorkWindow(NamedTuple):
    start: time
    end: time


def _resolve_imaginary(dt: datetime) -> datetime:
    """處理夏令時間跳轉造成的不存在時間。"""
    try:
        return tz.resolve_imaginary(dt)
    except AttributeError:
        return dt


def _with_fixed_offset(dt: datetime) -> datetime:
    """以固定偏移複製 datetime，確保算術呈現實際經過時間。"""
    offset = dt.utcoffset()
    if offset is None:
        return dt
    name = dt.tzname() or ""
    return dt.replace(tzinfo=timezone(offset, name=name))


def get_timezone(name: str) -> tz.tzinfo:
    """依名稱取得時區資訊。"""
    zone = tz.gettz(name)
    if zone is None:
        raise ValueError(f"找不到時區：{name}")
    return zone


def now_utc() -> datetime:
    """取得目前 UTC 時間。"""
    return datetime.now(timezone.utc)


def ensure_local(dt: datetime, zone_name: str) -> datetime:
    """將時間轉換為指定時區，並解決不存在的本地時間。"""
    zone = get_timezone(zone_name)
    if dt.tzinfo is None:
        localized = dt.replace(tzinfo=zone)
    else:
        localized = dt.astimezone(zone)
    return _resolve_imaginary(localized)


def ensure_utc(dt: datetime) -> datetime:
    """確保回傳 UTC aware datetime。"""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def to_local(dt: datetime, zone_name: str) -> datetime:
    """將 UTC 時間轉成本地時區。"""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    localized = dt.astimezone(get_timezone(zone_name))
    return _resolve_imaginary(localized)


def to_utc(dt: datetime, zone_name: str) -> datetime:
    """將本地時間轉為 UTC。"""
    local_dt = ensure_local(dt, zone_name)
    return local_dt.astimezone(timezone.utc)


def combine_local_datetime(day: date, local_time: time, zone_name: str) -> datetime:
    """將日期與本地時間結合，處理 DST 跨越情境。"""
    naive = datetime.combine(day, local_time)
    return ensure_local(naive, zone_name)


def local_day_bounds(target_date: date, zone_name: str) -> tuple[datetime, datetime]:
    """回傳指定日期在本地時區的起訖時間。"""
    start_local = combine_local_datetime(target_date, time.min, zone_name)
    end_local = combine_local_datetime(target_date + timedelta(days=1), time.min, zone_name)
    return _with_fixed_offset(start_local), _with_fixed_offset(end_local)


def is_same_local_day(dt: datetime, target_date: date, zone_name: str) -> bool:
    """判斷時間在指定時區下是否屬於目標日期。"""
    local_dt = ensure_local(dt, zone_name)
    return local_dt.date() == target_date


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
    current = _resolve_imaginary(day_start)
    for _ in range(count):
        next_point = _resolve_imaginary(current + delta)
        yield current, next_point
        current = next_point
