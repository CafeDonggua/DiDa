"""報表聚合測試。"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from dateutil import tz

from dida.models.slot import SlotStatus
from dida.reporting.aggregator import ReportAggregator
from dida.scheduler.slot_engine import SlotEngine
from dida.storage.engine import init_db


def test_daily_report_summarizes_projects_and_tags(temp_db_path, base_config):
    """聚合器應統計專案/標籤用時並辨識補登狀態。"""
    config = base_config.copy()
    init_db(temp_db_path)
    engine = SlotEngine(config)

    target_date = date(2024, 1, 1)
    slots = engine.ensure_slots_for_day(target_date)

    engine.record_commit(
        slot_id=slots[0].id,
        title="撰寫規格",
        notes="整理需求",
        duration_minutes=30,
        links=[],
        projects=["研究"],
        tags=["doc"],
        created_at=datetime(2024, 1, 1, 9, 30, tzinfo=tz.gettz(config["timezone"])),
    )

    engine.slot_repo.set_status(slots[1].id, SlotStatus.MISSED)
    engine.retro_fill_slot(
        slot_id=slots[1].id,
        title="修復錯誤",
        notes=None,
        duration_minutes=20,
        links=[],
        projects=["開發"],
        tags=["bugfix", "retro"],
        created_at=datetime(2024, 1, 1, 10, 0, tzinfo=tz.gettz(config["timezone"])),
    )

    engine.slot_repo.set_status(slots[2].id, SlotStatus.MISSED)

    aggregator = ReportAggregator(config)
    report = aggregator.build_daily_report(target_date)

    assert report.total_slots == len(slots)
    assert report.status_counts[SlotStatus.COMMITTED] == 2
    assert report.status_counts[SlotStatus.MISSED] == 1
    assert report.filled_late_count == 1
    assert report.total_logged_minutes == 50

    project_totals = {row.name: row.minutes for row in report.project_totals}
    assert project_totals["研究"] == 30
    assert project_totals["開發"] == 20

    tag_totals = {row.name: row.minutes for row in report.tag_totals}
    assert tag_totals["doc"] == 30
    assert tag_totals["bugfix"] == 20
    assert tag_totals["retro"] == 20

    assert slots[2].id in report.missed_slot_ids
    assert slots[3].id in report.empty_slot_ids

    assert len(report.highlights) == 2
    late_highlight = report.highlights[1]
    assert late_highlight.filled_late is True
    assert set(late_highlight.projects) == {"開發"}
    assert set(late_highlight.tags) == {"bugfix", "retro"}


def test_build_export_path_creates_versioned_files(tmp_path, base_config):
    config = base_config.copy()
    config["data_directory"] = str(tmp_path)
    config["database_path"] = str(tmp_path / "dida.sqlite")
    config["log_path"] = str(tmp_path / "dida.log")

    aggregator = ReportAggregator(config)

    first_path = aggregator.build_export_path(date(2024, 1, 1), ".md")
    assert first_path.parent == Path(tmp_path, "reports", "md")
    first_path.write_text("# 報告", encoding="utf-8")

    second_path = aggregator.build_export_path(date(2024, 1, 1), ".md")
    assert second_path.name.endswith("_v2.md")
    second_path.write_text("# 報告2", encoding="utf-8")

    custom_dir = tmp_path / "custom"
    custom_first = aggregator.build_export_path(date(2024, 1, 2), ".csv", custom_dir)
    assert custom_first.parent == custom_dir
