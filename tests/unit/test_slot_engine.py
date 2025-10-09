"""Slot 引擎核心行為測試。"""

from __future__ import annotations

from datetime import date, datetime

from dateutil import tz

from dida.scheduler.slot_engine import SlotEngine
from dida.storage.engine import init_db
from dida.utils.time import to_local
from dida.models.slot import SlotStatus


def test_generate_slots_creates_expected_number(temp_db_path, base_config):
    config = base_config.copy()
    config["work_hours_end"] = "11:00"  # 09:00-11:00，30 分鐘槽 => 4 個槽

    init_db(temp_db_path)
    engine = SlotEngine(config)

    slots = engine.ensure_slots_for_day(date(2024, 1, 1))

    assert len(slots) == 4
    first_start_local = to_local(slots[0].start_utc, config["timezone"])
    assert first_start_local.hour == 9
    assert slots[0].status is SlotStatus.EMPTY


def test_mark_overdue_slots_marks_empty_to_missed(temp_db_path, base_config):
    config = base_config.copy()
    config["work_hours_end"] = "10:00"  # 僅 2 個槽，便於驗證

    init_db(temp_db_path)
    engine = SlotEngine(config)
    engine.ensure_slots_for_day(date(2024, 1, 1))

    now_local = datetime(2024, 1, 1, 9, 36, tzinfo=tz.gettz(config["timezone"]))
    changed = engine.mark_overdue_slots(now_local)

    assert changed == 1
    slots = engine.get_slots_for_day(date(2024, 1, 1))
    assert slots[0].status is SlotStatus.MISSED
    assert slots[1].status is SlotStatus.EMPTY
