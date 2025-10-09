"""整合測試：提交流程。"""

from __future__ import annotations

from datetime import date, datetime

from dateutil import tz

from dida.models.slot import SlotStatus
from dida.scheduler.slot_engine import SlotEngine
from dida.storage.engine import init_db


def test_commit_flow_marks_slot_committed(temp_db_path, base_config):
    config = base_config.copy()

    init_db(temp_db_path)
    engine = SlotEngine(config)
    slots = engine.ensure_slots_for_day(date(2024, 1, 1))
    target_slot = slots[0]

    commit = engine.record_commit(
        slot_id=target_slot.id,
        title="撰寫規格",
        notes="完成 Dida 規格初稿",
        duration_minutes=30,
        links=[],
        projects=[],
        tags=[],
        created_at=datetime(2024, 1, 1, 9, 32, tzinfo=tz.gettz(config["timezone"])),
    )

    refreshed_slot = engine.get_slot(target_slot.id)
    assert refreshed_slot.status is SlotStatus.COMMITTED
    assert refreshed_slot.commit_id == commit.id

    # 再次標記逾時不應影響已提交槽
    changed = engine.mark_overdue_slots(datetime(2024, 1, 1, 10, 0, tzinfo=tz.gettz(config["timezone"])))
    assert changed == 0
