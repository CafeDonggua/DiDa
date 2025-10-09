"""端到端測試：報表匯出。"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from dateutil import tz
from typer.testing import CliRunner

from dida.cli.main import app
from dida.models.slot import SlotStatus
from dida.scheduler.slot_engine import SlotEngine
from dida.storage.engine import init_db


def _seed_day(engine: SlotEngine, target_day: date, timezone_name: str) -> None:
    slots = engine.ensure_slots_for_day(target_day)
    local_zone = tz.gettz(timezone_name)

    engine.record_commit(
        slot_id=slots[0].id,
        title=f"設計討論 {target_day.day}",
        notes="集體檢視 API",
        duration_minutes=30,
        links=[],
        projects=["研究"],
        tags=["doc"],
        created_at=datetime(target_day.year, target_day.month, target_day.day, 9, 0, tzinfo=local_zone),
    )

    engine.slot_repo.set_status(slots[1].id, SlotStatus.MISSED)

    engine.record_commit(
        slot_id=slots[2].id,
        title=f"實作功能 {target_day.day}",
        notes=None,
        duration_minutes=30,
        links=[],
        projects=["開發"],
        tags=["code"],
        created_at=datetime(target_day.year, target_day.month, target_day.day, 11, 0, tzinfo=local_zone),
    )


def test_export_reports_generates_md_and_csv(monkeypatch, base_config, temp_db_path, tmp_path):
    config = base_config.copy()
    init_db(temp_db_path)
    engine = SlotEngine(config)

    day1 = date(2024, 1, 2)
    day2 = date(2024, 1, 3)
    _seed_day(engine, day1, config["timezone"])
    _seed_day(engine, day2, config["timezone"])

    def fake_load_config(_path: str | None):
        return config

    monkeypatch.setattr("dida.cli.commands.export.load_runtime_config", fake_load_config)
    monkeypatch.setattr("dida.cli.commands.export.prepare_logging", lambda *_: None)

    output_dir = tmp_path / "reports"
    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "export",
            "--start",
            day1.isoformat(),
            "--end",
            day2.isoformat(),
            "--format",
            "md,csv",
            "--output",
            str(output_dir),
        ],
    )

    assert result.exit_code == 0
    md_file = output_dir / f"{day1.isoformat()}.md"
    csv_file = output_dir / f"{day1.isoformat()}.csv"
    md_file_2 = output_dir / f"{day2.isoformat()}.md"
    csv_file_2 = output_dir / f"{day2.isoformat()}.csv"

    for path in (md_file, csv_file, md_file_2, csv_file_2):
        assert path.exists()

    md_content = md_file.read_text(encoding="utf-8")
    assert "設計討論" in md_content
    assert "實作功能" in md_content

    csv_content = csv_file.read_text(encoding="utf-8")
    assert "研究" in csv_content
    assert "開發" in csv_content
