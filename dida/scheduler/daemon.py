"""APScheduler 守護程式封裝。"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from apscheduler.schedulers.background import BackgroundScheduler
from dateutil import tz

from dida.notify.base import get_notifier
from dida.scheduler.slot_engine import SlotEngine


class DidaDaemon:
    """管理 APScheduler，負責定期檢查槽狀態。"""

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.engine = SlotEngine(config)
        self.scheduler = BackgroundScheduler(timezone=config["timezone"])
        self.notifier = get_notifier()
        self._running = False

    def start(self) -> None:
        if self._running:
            return
        self.scheduler.add_job(self._tick, "interval", minutes=1, id="dida.tick", replace_existing=True)
        self.scheduler.start()
        self._running = True

    def stop(self) -> None:
        if not self._running:
            return
        self.scheduler.shutdown(wait=False)
        self._running = False

    def status(self) -> str:
        return "running" if self._running else "stopped"

    def _tick(self) -> None:
        now = datetime.now(tz=tz.gettz(self.engine.timezone_name))
        changed = self.engine.mark_overdue_slots(now)
        if changed:
            self.notifier.notify("Dida 錯過提醒", f"{changed} 個時間槽已逾時，需補登。")
