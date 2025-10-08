"""時間槽引擎，負責生成槽並處理提交/逾時。"""

from __future__ import annotations

import logging
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from dateutil import tz

from dida.models.commit import CommitEntry
from dida.models.slot import Slot, SlotStatus
from dida.scheduler.policies import ensure_commit_duration, should_mark_missed
from dida.storage.repositories import CommitRepository, SlotRepository
from dida.utils.time import combine_local_datetime, parse_work_window


logger = logging.getLogger(__name__)


class SlotEngine:
    """負責管理每日時間槽與提交狀態。"""

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.database_path = Path(config["database_path"])
        self.slot_minutes = int(config["slot_minutes"])
        self.grace_minutes = int(config["grace_minutes"])
        self.timezone_name = str(config["timezone"])
        self.allow_same_day_retro_fill = bool(config.get("allow_same_day_retro_fill", True))
        self.slot_repo = SlotRepository(self.database_path)
        self.commit_repo = CommitRepository(self.database_path)

    # -- Slot 管理 ---------------------------------------------------------

    def ensure_slots_for_day(self, day: date) -> list[Slot]:
        """確保當日槽存在，若無則生成。"""
        existing = self.slot_repo.list_for_day(day, self.timezone_name)
        if existing:
            return existing

        window = parse_work_window(self.config["work_hours_start"], self.config["work_hours_end"])
        start_local = combine_local_datetime(day, window.start, self.timezone_name)
        end_local = combine_local_datetime(day, window.end, self.timezone_name)
        if end_local <= start_local:
            end_local = combine_local_datetime(day + timedelta(days=1), window.end, self.timezone_name)

        total_minutes = int((end_local - start_local).total_seconds() // 60)
        slot_count = max(1, total_minutes // self.slot_minutes)

        slots: list[Slot] = []
        current_start = start_local
        for _ in range(slot_count):
            current_end = current_start + timedelta(minutes=self.slot_minutes)
            slots.append(
                Slot(
                    start_utc=current_start.astimezone(timezone.utc),
                    end_utc=current_end.astimezone(timezone.utc),
                    status=SlotStatus.EMPTY,
                    filled_late=False,
                )
            )
            current_start = current_end
        created = self.slot_repo.create_many(slots)
        logger.info(
            "已產生 %s 個時間槽（%s 至 %s，時區：%s）",
            len(created),
            start_local.isoformat(),
            current_end.isoformat(),
            self.timezone_name,
        )
        return created

    def get_slots_for_day(self, day: date) -> list[Slot]:
        return self.slot_repo.list_for_day(day, self.timezone_name)

    def get_slot(self, slot_id: int) -> Slot:
        slot = self.slot_repo.get(slot_id)
        if slot is None:
            raise ValueError("找不到指定的時間槽")
        return slot

    # -- 逾時處理 ---------------------------------------------------------

    def mark_overdue_slots(self, now: datetime) -> int:
        """將逾時未提交的槽標記為 missed."""
        if now.tzinfo is None:
            now = now.replace(tzinfo=tz.gettz(self.timezone_name) or timezone.utc)
        now_utc = now.astimezone(timezone.utc)

        pending = self.slot_repo.get_pending_before(now_utc, self.grace_minutes)
        changed = 0
        for slot in pending:
            if should_mark_missed(slot, now_utc, self.grace_minutes):
                self.slot_repo.set_status(slot.id, SlotStatus.MISSED)
                logger.warning(
                    "時間槽 #%s 於 %s 已逾時並標記為 missed（deadline：%s）",
                    slot.id,
                    now.isoformat(),
                    (slot.end_utc + timedelta(minutes=self.grace_minutes)).isoformat(),
                )
                changed += 1
        if changed:
            logger.info("本次逾時檢查共更新 %s 個時間槽為 missed", changed)
        return changed

    # -- 提交 -------------------------------------------------------------

    def record_commit(
        self,
        slot_id: int,
        title: str,
        notes: str | None,
        duration_minutes: int,
        links: list[str],
        projects: list[str] | None,
        tags: list[str] | None,
        created_at: datetime | None = None,
        *,
        allow_missed: bool = False,
        mark_filled_late: bool = False,
    ) -> CommitEntry:
        """在指定槽提交紀錄，並更新槽狀態。"""
        slot = self.get_slot(slot_id)
        if slot.status is SlotStatus.MISSED and not allow_missed:
            raise ValueError("該時間槽已逾時，不可提交")
        if slot.status is SlotStatus.COMMITTED:
            raise ValueError("該時間槽已完成提交")

        ensure_commit_duration(slot, duration_minutes)

        if created_at is None:
            created_at = datetime.now(tz=tz.gettz(self.timezone_name))
        if created_at.tzinfo is None:
            created_at = created_at.replace(tzinfo=tz.gettz(self.timezone_name))

        commit = CommitEntry(
            title=title,
            notes=notes,
            duration_min=duration_minutes,
            created_utc=created_at.astimezone(timezone.utc),
            links=links or [],
            filled_from_slot=slot.id,
        )
        stored_commit = self.commit_repo.create_with_relations(
            commit,
            project_names=list(projects or []),
            tag_names=list(tags or []),
        )
        self.slot_repo.set_status(
            slot.id,
            SlotStatus.COMMITTED,
            commit_id=stored_commit.id,
            filled_late=mark_filled_late,
        )
        log_template = (
            "時間槽 #%s 已提交：Commit #%s「%s」，耗時 %s 分鐘（filled_late=%s，專案=%s，標籤=%s）"
        )
        logger.info(
            log_template,
            slot.id,
            stored_commit.id,
            stored_commit.title,
            duration_minutes,
            mark_filled_late,
            projects or [],
            tags or [],
        )
        return stored_commit

    def retro_fill_slot(
        self,
        slot_id: int,
        title: str,
        notes: str | None,
        duration_minutes: int,
        links: list[str],
        projects: list[str],
        tags: list[str],
        created_at: datetime,
    ) -> CommitEntry:
        """對逾時槽進行一次補登。"""
        if not self.allow_same_day_retro_fill:
            raise ValueError("目前設定不允許當日補登")

        slot = self.get_slot(slot_id)
        if slot.status is not SlotStatus.MISSED:
            raise ValueError("僅能補登逾時槽")
        if slot.filled_late:
            raise ValueError("該時間槽已補登，無法再次補登")

        logger.info("開始補登時間槽 #%s", slot_id)
        commit = self.record_commit(
            slot_id=slot_id,
            title=title,
            notes=notes,
            duration_minutes=duration_minutes,
            links=links,
            projects=projects,
            tags=tags,
            created_at=created_at,
            allow_missed=True,
            mark_filled_late=True,
        )
        logger.info("時間槽 #%s 補登完成：Commit #%s", slot_id, commit.id)
        return commit
