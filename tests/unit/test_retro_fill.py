"""補登規則測試。"""

from __future__ import annotations

from datetime import date, datetime, timedelta

import pytest
from dateutil import tz

from dida.scheduler.slot_engine import SlotEngine
from dida.storage.engine import init_db
from dida.models.slot import SlotStatus


def _force_miss_slot(engine: SlotEngine, slot_id: int, timezone_name: str) -> None:
    slot = engine.get_slot(slot_id)
    overdue_time = slot.end_utc + timedelta(minutes=engine.grace_minutes + 1)
    engine.mark_overdue_slots(
        datetime.fromisoformat(overdue_time.isoformat()).astimezone(tz.gettz(timezone_name))
    )
    refreshed = engine.get_slot(slot_id)
    if refreshed.status is not SlotStatus.MISSED:
        engine.slot_repo.set_status(slot_id, SlotStatus.MISSED)


def test_retro_fill_allows_once_for_missed_slot(temp_db_path, base_config):
    config = base_config.copy()
    init_db(temp_db_path)
    engine = SlotEngine(config)
    slots = engine.ensure_slots_for_day(date(2024, 1, 1))
    target_slot = slots[0]

    _force_miss_slot(engine, target_slot.id, config["timezone"])
    missed_slot = engine.get_slot(target_slot.id)
    assert missed_slot.status is SlotStatus.MISSED

    engine.retro_fill_slot(
        slot_id=missed_slot.id,
        title="補登設計",
        notes="補登早上時間",
        duration_minutes=30,
        links=["https://example.com"],
        projects=["設計"],
        tags=["retro"],
        created_at=datetime(2024, 1, 1, 16, 0, tzinfo=tz.gettz(config["timezone"])),
    )

    refreshed = engine.get_slot(missed_slot.id)
    assert refreshed.status is SlotStatus.COMMITTED
    assert refreshed.filled_late is True

    with pytest.raises(ValueError):
        engine.retro_fill_slot(
            slot_id=missed_slot.id,
            title="再次補登",
            notes=None,
            duration_minutes=15,
            links=[],
            projects=[],
            tags=[],
            created_at=datetime(2024, 1, 1, 17, 0, tzinfo=tz.gettz(config["timezone"])),
        )


def test_retro_fill_disabled_in_config(temp_db_path, base_config):
    config = base_config.copy()
    config["allow_same_day_retro_fill"] = False

    init_db(temp_db_path)
    engine = SlotEngine(config)
    slots = engine.ensure_slots_for_day(date(2024, 1, 1))
    target_slot = slots[0]
    _force_miss_slot(engine, target_slot.id, config["timezone"])

    with pytest.raises(ValueError):
        engine.retro_fill_slot(
            slot_id=target_slot.id,
            title="補登提案",
            notes=None,
            duration_minutes=20,
            links=[],
            projects=[],
            tags=[],
            created_at=datetime(2024, 1, 1, 12, 0, tzinfo=tz.gettz(config["timezone"])),
        )
