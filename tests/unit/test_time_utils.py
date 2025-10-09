"""時間工具函式行為測試。"""

from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

from dida.utils.time import (
    combine_local_datetime,
    ensure_utc,
    is_same_local_day,
    iter_slots,
    local_day_bounds,
)


def test_local_day_bounds_regular_day():
    start, end = local_day_bounds(date(2024, 1, 1), "Asia/Taipei")
    assert end - start == timedelta(days=1)
    assert start.tzinfo is not None
    assert end.tzinfo is not None


def test_local_day_bounds_handles_dst_spring_forward():
    start, end = local_day_bounds(date(2024, 3, 10), "America/New_York")
    assert end - start == timedelta(hours=23)
    assert start.utcoffset() != end.utcoffset()


def test_local_day_bounds_handles_dst_fall_back():
    start, end = local_day_bounds(date(2024, 11, 3), "America/New_York")
    assert end - start == timedelta(hours=25)
    assert start.utcoffset() != end.utcoffset()


def test_combine_local_datetime_resolves_nonexistent_time():
    dt = combine_local_datetime(date(2024, 3, 10), time(2, 30), "America/New_York")
    assert dt.hour == 3
    assert dt.minute == 30


def test_is_same_local_day_respects_timezones():
    utc_dt = datetime(2024, 1, 1, 2, 0, tzinfo=timezone.utc)
    assert is_same_local_day(utc_dt, date(2024, 1, 1), "Asia/Taipei")
    assert not is_same_local_day(utc_dt, date(2024, 1, 1), "America/New_York")


def test_iter_slots_skips_imaginary_gap():
    start = combine_local_datetime(date(2024, 3, 10), time(1, 30), "America/New_York")
    slots = list(iter_slots(start, 30, 2))
    first_end = slots[0][1]
    second_start = slots[1][0]
    assert first_end.hour == 3 and first_end.minute == 0
    assert second_start == first_end
    assert slots[1][1].hour == 3 and slots[1][1].minute == 30


def test_ensure_utc_converts_naive_datetime():
    local_dt = datetime(2024, 1, 1, 10, 0)
    utc_dt = ensure_utc(local_dt)
    assert utc_dt.tzinfo == timezone.utc
