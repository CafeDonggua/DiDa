"""報表聚合邏輯。"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from dida.models.slot import SlotStatus
from dida.storage.repositories import CommitRepository, SlotRepository
from dida.utils.time import to_local

UNASSIGNED_PROJECT_NAME = "未分類"


@dataclass(slots=True)
class SummaryRow:
    """聚合後的統計列。"""

    name: str
    minutes: int


@dataclass(slots=True)
class Highlight:
    """紀要條目，描述一次提交。"""

    commit_id: int
    title: str
    duration_min: int
    created_local: datetime
    notes: str | None
    projects: list[str]
    tags: list[str]
    filled_late: bool


@dataclass(slots=True)
class DailyReport:
    """單日報表資料。"""

    date: date
    timezone: str
    total_slots: int
    status_counts: dict[SlotStatus, int]
    filled_late_count: int
    total_logged_minutes: int
    project_totals: list[SummaryRow]
    tag_totals: list[SummaryRow]
    highlights: list[Highlight]
    empty_slot_ids: list[int]
    missed_slot_ids: list[int]


class ReportAggregator:
    """負責整理提交與槽資訊，產生日結算報表。"""

    def __init__(self, config: dict[str, Any]):
        self.config = config
        self.database_path = Path(config["database_path"])
        self.data_directory = Path(config["data_directory"])
        self.reports_directory = self.data_directory / "reports"
        self.timezone_name = str(config["timezone"])
        self.slot_repo = SlotRepository(self.database_path)
        self.commit_repo = CommitRepository(self.database_path)

    # -- 輔助 -------------------------------------------------------------

    def ensure_reports_directory(self) -> Path:
        """確保報表輸出目錄存在。"""
        self.reports_directory.mkdir(parents=True, exist_ok=True)
        return self.reports_directory

    def build_export_path(self, target_date: date, extension: str, output_dir: Path | None = None) -> Path:
        """以預設命名規則產生輸出檔案路徑，若檔案存在則建立版本化副本。"""
        suffix = extension.removeprefix(".")
        if output_dir:
            base_dir = Path(output_dir)
        else:
            reports_base = self.ensure_reports_directory()
            base_dir = reports_base / suffix
        base_dir.mkdir(parents=True, exist_ok=True)

        stem = target_date.isoformat()
        candidate = base_dir / f"{stem}.{suffix}"
        version = 2
        while candidate.exists():
            candidate = base_dir / f"{stem}_v{version}.{suffix}"
            version += 1
        return candidate

    # -- 主邏輯 ----------------------------------------------------------

    def build_daily_report(self, target_date: date) -> DailyReport:
        """聚合指定日期的提交與槽狀態。"""
        slots = self.slot_repo.list_for_day(target_date, self.timezone_name)
        if not slots:
            status_counts = {status: 0 for status in SlotStatus}
            return DailyReport(
                date=target_date,
                timezone=self.timezone_name,
                total_slots=0,
                status_counts=status_counts,
                filled_late_count=0,
                total_logged_minutes=0,
                project_totals=[],
                tag_totals=[],
                highlights=[],
                empty_slot_ids=[],
                missed_slot_ids=[],
            )

        status_counter = Counter(slot.status for slot in slots)
        status_counts = {status: status_counter.get(status, 0) for status in SlotStatus}
        filled_late_count = sum(1 for slot in slots if slot.filled_late)

        empty_slot_ids = sorted(
            slot.id for slot in slots if slot.id is not None and slot.status is SlotStatus.EMPTY
        )
        missed_slot_ids = sorted(
            slot.id for slot in slots if slot.id is not None and slot.status is SlotStatus.MISSED
        )

        commit_ids = {slot.commit_id for slot in slots if slot.commit_id is not None}
        commits = self.commit_repo.get_many(commit_ids)
        project_map = self.commit_repo.list_projects_for_commits(commit_ids)
        tag_map = self.commit_repo.list_tags_for_commits(commit_ids)
        slot_by_commit = {slot.commit_id: slot for slot in slots if slot.commit_id is not None}

        project_totals_map: dict[str, int] = defaultdict(int)
        tag_totals_map: dict[str, int] = defaultdict(int)
        highlights: list[Highlight] = []
        total_minutes = 0

        for commit_id in sorted(commits.keys()):
            commit = commits[commit_id]
            total_minutes += commit.duration_min

            project_names = project_map.get(commit_id, [])
            if project_names:
                for name in project_names:
                    project_totals_map[name] += commit.duration_min
            else:
                project_totals_map[UNASSIGNED_PROJECT_NAME] += commit.duration_min

            for tag_name in tag_map.get(commit_id, []):
                tag_totals_map[tag_name] += commit.duration_min

            created_local = to_local(commit.created_utc, self.timezone_name)
            slot = slot_by_commit.get(commit_id)
            filled_late = bool(slot and slot.filled_late)

            highlight = Highlight(
                commit_id=commit_id,
                title=commit.title,
                duration_min=commit.duration_min,
                created_local=created_local,
                notes=commit.notes,
                projects=sorted(project_names),
                tags=sorted(tag_map.get(commit_id, [])),
                filled_late=filled_late,
            )
            highlights.append(highlight)

        project_totals = sorted(
            (SummaryRow(name=name, minutes=minutes) for name, minutes in project_totals_map.items()),
            key=lambda row: (-row.minutes, row.name),
        )
        tag_totals = sorted(
            (SummaryRow(name=name, minutes=minutes) for name, minutes in tag_totals_map.items()),
            key=lambda row: (-row.minutes, row.name),
        )
        highlights.sort(key=lambda item: item.created_local)

        return DailyReport(
            date=target_date,
            timezone=self.timezone_name,
            total_slots=len(slots),
            status_counts=status_counts,
            filled_late_count=filled_late_count,
            total_logged_minutes=total_minutes,
            project_totals=project_totals,
            tag_totals=tag_totals,
            highlights=highlights,
            empty_slot_ids=empty_slot_ids,
            missed_slot_ids=missed_slot_ids,
        )
