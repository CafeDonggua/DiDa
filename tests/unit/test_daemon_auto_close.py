"""DidaDaemon 自動 close-day 測試。"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from dateutil import tz

from dida.models.slot import SlotStatus
from dida.scheduler.daemon import DidaDaemon
from dida.scheduler.slot_engine import SlotEngine
from dida.storage.engine import init_db
from dida.utils.time import to_local


class DummyNotifier:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str]] = []

    def notify(self, title: str, message: str) -> None:
        self.messages.append((title, message))


class DummyScheduler:
    def __init__(self) -> None:
        self.jobs = []
        self.started = False

    def add_job(self, func, trigger, **kwargs) -> None:  # noqa: D401 - 簡化測試
        self.jobs.append((func, trigger, kwargs))

    def start(self) -> None:
        self.started = True

    def shutdown(self, wait: bool = False) -> None:
        self.started = False


def _prepare_day(config: dict[str, str], day: date, mark_second_as_missed: bool = True) -> None:
    engine = SlotEngine(config)
    slots = engine.ensure_slots_for_day(day)
    first_slot_local = to_local(slots[0].start_utc, config["timezone"])
    engine.record_commit(
        slot_id=slots[0].id,
        title="測試提交",
        notes=None,
        duration_minutes=30,
        links=[],
        projects=["研究"],
        tags=[],
        created_at=first_slot_local,
    )
    if mark_second_as_missed and len(slots) > 1:
        engine.slot_repo.set_status(slots[1].id, SlotStatus.MISSED)


def test_daemon_auto_closes_day(monkeypatch, base_config, temp_db_path):
    config = base_config.copy()
    config["work_hours_end"] = "10:00"
    init_db(temp_db_path)

    target_day = date(2024, 1, 1)
    _prepare_day(config, target_day)

    notifier = DummyNotifier()
    monkeypatch.setattr("dida.scheduler.daemon.get_notifier", lambda: notifier)

    daemon = DidaDaemon(config)
    now = datetime(2024, 1, 1, 10, 10, tzinfo=tz.gettz(config["timezone"]))
    daemon._handle_close_day(now)

    assert any("日結算完成" in title for title, _ in notifier.messages)
    reports_dir = Path(config["data_directory"]) / "reports"
    assert (reports_dir / "md" / "2024-01-01.md").exists()
    assert (reports_dir / "csv" / "2024-01-01.csv").exists()


def test_daemon_pending_reminder_same_day(monkeypatch, base_config, temp_db_path):
    config = base_config.copy()
    init_db(temp_db_path)

    target_day = date(2024, 1, 1)
    _prepare_day(config, target_day, mark_second_as_missed=False)

    notifier = DummyNotifier()
    monkeypatch.setattr("dida.scheduler.daemon.get_notifier", lambda: notifier)

    daemon = DidaDaemon(config)
    now = datetime(2024, 1, 1, 18, 0, tzinfo=tz.gettz(config["timezone"]))
    daemon._handle_close_day(now)

    pending = [message for title, message in notifier.messages if title == "Dida 待補提醒"]
    assert pending
    assert "待補時段清單" in pending[0]


def test_daemon_backlog_summary_next_day(monkeypatch, base_config, temp_db_path):
    config = base_config.copy()
    init_db(temp_db_path)
    target_day = date(2024, 1, 1)
    _prepare_day(config, target_day, mark_second_as_missed=False)

    notifier = DummyNotifier()
    monkeypatch.setattr("dida.scheduler.daemon.get_notifier", lambda: notifier)

    daemon = DidaDaemon(config)
    next_day = datetime(2024, 1, 2, 9, 0, tzinfo=tz.gettz(config["timezone"]))
    daemon._handle_close_day(next_day)

    backlog = [message for title, message in notifier.messages if title == "Dida 待補提醒"]
    assert backlog
    assert "尚有" in backlog[0]
    assert "待補時段清單" in backlog[0]


def test_daemon_start_triggers_initial_check(monkeypatch, base_config, temp_db_path):
    config = base_config.copy()
    init_db(temp_db_path)
    target_day = date(2024, 1, 1)
    _prepare_day(config, target_day, mark_second_as_missed=False)

    notifier = DummyNotifier()
    monkeypatch.setattr("dida.scheduler.daemon.get_notifier", lambda: notifier)

    daemon = DidaDaemon(config)
    dummy_scheduler = DummyScheduler()
    monkeypatch.setattr(daemon, "scheduler", dummy_scheduler)

    called = []

    def fake_handle(now):
        called.append(now)

    monkeypatch.setattr(daemon, "_handle_close_day", fake_handle)

    daemon.start()

    assert dummy_scheduler.started is True
    assert called  # 確認啟動時立即檢查 backlog
