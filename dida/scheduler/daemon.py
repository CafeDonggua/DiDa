"""APScheduler 守護程式封裝。"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta
from typing import Any, Iterable

from apscheduler.schedulers.background import BackgroundScheduler
from dateutil import tz

from dida.models.slot import SlotStatus
from dida.notify.base import format_backlog_summary, format_pending_slots, get_notifier
from dida.reporting.aggregator import DailyReport, ReportAggregator
from dida.reporting.exporters import resolve_formats
from dida.scheduler.slot_engine import SlotEngine
from dida.utils.time import ensure_utc


class DidaDaemon:
    """管理 APScheduler，負責定期檢查槽狀態。"""

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.engine = SlotEngine(config)
        self.scheduler = BackgroundScheduler(timezone=config["timezone"])
        self.notifier = get_notifier()
        self.report_aggregator = ReportAggregator(config)
        self._running = False
        self._closed_dates: set[date] = set()
        self._pending_reminders: set[date] = set()
        self.logger = logging.getLogger(__name__)

    def start(self) -> None:
        if self._running:
            return
        self.scheduler.add_job(self._tick, "interval", minutes=1, id="dida.tick", replace_existing=True)
        self.scheduler.start()
        self._running = True
        self.logger.info("Dida 守護程式已啟動（時區：%s）", self.engine.timezone_name)
        now_local = datetime.now(tz=tz.gettz(self.engine.timezone_name))
        self._handle_close_day(now_local)

    def stop(self) -> None:
        if not self._running:
            return
        self.scheduler.shutdown(wait=False)
        self._running = False
        self.logger.info("Dida 守護程式已停止")

    def status(self) -> str:
        return "running" if self._running else "stopped"

    def _tick(self) -> None:
        now_local = datetime.now(tz=tz.gettz(self.engine.timezone_name))
        self.logger.debug("tick 執行，當前時間：%s", now_local.isoformat())
        changed = self.engine.mark_overdue_slots(now_local)
        if changed:
            message = f"{changed} 個時間槽已逾時，需補登。"
            self.logger.warning("逾時提醒：%s", message)
            self.notifier.notify("Dida 錯過提醒", message)
        self._handle_close_day(now_local)

    # -- Close-day --------------------------------------------------------

    def _handle_close_day(self, now_local: datetime) -> None:
        """檢查當日前後是否需觸發日結算。"""
        for target_date in self._candidate_dates(now_local):
            self._process_close_day_for_date(target_date, now_local)

    def _candidate_dates(self, now_local: datetime) -> Iterable[date]:
        today = now_local.date()
        yield today
        yield today - timedelta(days=1)

    def _process_close_day_for_date(self, target_date: date, now_local: datetime) -> None:
        if target_date in self._closed_dates:
            self.logger.debug("日期 %s 已結算，略過", target_date)
            return

        slots = self.engine.slot_repo.list_for_day(target_date, self.engine.timezone_name)
        if not slots:
            if target_date == now_local.date():
                slots = self.engine.ensure_slots_for_day(target_date)
            else:
                return
        if not slots:
            return

        last_end_utc = max(ensure_utc(slot.end_utc) for slot in slots)
        deadline_utc = last_end_utc + timedelta(minutes=self.engine.grace_minutes)
        if ensure_utc(now_local) < deadline_utc:
            return

        report = self.report_aggregator.build_daily_report(target_date)
        if report.empty_slot_ids:
            if target_date not in self._pending_reminders:
                self._pending_reminders.add(target_date)
                pending_slots = [
                    slot
                    for slot in slots
                    if slot.status in (SlotStatus.EMPTY, SlotStatus.MISSED)
                ]
                if target_date == now_local.date():
                    prefix = (
                        f"{target_date.isoformat()} 仍有 {len(report.empty_slot_ids)} 個時間槽為空，請補填或標記。"
                    )
                else:
                    prefix = f"{target_date.isoformat()} {format_backlog_summary(len(pending_slots))}"
                details = format_pending_slots(pending_slots, self.engine.timezone_name)
                reminder = f"{prefix}\n{details}"
                self.logger.info("待補提醒：%s", reminder.replace("\n", " | "))
                self.notifier.notify("Dida 待補提醒", reminder)
            return

        exported_paths = self._export_daily_report(target_date, report)
        self._pending_reminders.discard(target_date)
        self._closed_dates.add(target_date)

        summary = (
            f"{target_date.isoformat()} 日結算完成。"
            f"總投入 {report.total_logged_minutes} 分鐘，"
            f"逾時 {len(report.missed_slot_ids)} 槽，"
            f"補登 {report.filled_late_count} 槽。"
        )
        if exported_paths:
            formatted_paths = "\n".join(f"- {path}" for path in exported_paths)
            summary = f"{summary}\n匯出：\n{formatted_paths}"
        self.logger.info("日結算完成：%s", summary.replace("\n", " | "))
        self.notifier.notify("Dida 日結算完成", summary)

    def _export_daily_report(self, target_date: date, report: DailyReport) -> list[str]:
        """匯出自動產生的報表。"""
        exported: list[str] = []
        for _, suffix, renderer in resolve_formats(["md", "csv"]):
            path = self.report_aggregator.build_export_path(target_date, suffix)
            content = renderer(report)
            path.write_text(content, encoding="utf-8")
            exported.append(str(path))
            self.logger.info("已輸出日結算報表：%s", path)
        return exported
