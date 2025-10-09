"""整合測試：close-day 指令。"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from dateutil import tz
from typer.testing import CliRunner

from dida.cli.main import app
from dida.models.slot import SlotStatus
from dida.scheduler.slot_engine import SlotEngine
from dida.storage.engine import init_db


def test_close_day_command_outputs_summary(monkeypatch, base_config, temp_db_path):
    config = base_config.copy()
    init_db(temp_db_path)
    engine = SlotEngine(config)

    target_date = date(2024, 1, 1)
    slots = engine.ensure_slots_for_day(target_date)
    engine.record_commit(
        slot_id=slots[0].id,
        title="撰寫規格",
        notes=None,
        duration_minutes=30,
        links=[],
        projects=["研究"],
        tags=["doc"],
        created_at=datetime(2024, 1, 1, 9, 30, tzinfo=tz.gettz(config["timezone"])),
    )
    engine.slot_repo.set_status(slots[1].id, SlotStatus.MISSED)

    def fake_load_config(_):
        return config

    monkeypatch.setattr("dida.cli.commands.close_day.load_runtime_config", fake_load_config)
    monkeypatch.setattr("dida.cli.commands.close_day.prepare_logging", lambda *_: None)

    runner = CliRunner()
    result = runner.invoke(app, ["close-day", "--date", "2024-01-01"])

    assert result.exit_code == 0
    assert "總投入時間：30 分鐘" in result.stdout
    assert "提醒：共有 1 個逾時槽可補登" in result.stdout
    assert "專案統計：" in result.stdout
    assert "研究：30 分" in result.stdout


def test_close_day_command_exports_files(monkeypatch, base_config, temp_db_path, tmp_path):
    config = base_config.copy()
    config["data_directory"] = str(tmp_path / "data")
    config["database_path"] = str(tmp_path / "data" / "dida.sqlite")
    config["log_path"] = str(tmp_path / "data" / "dida.log")
    init_db(Path(config["database_path"]))

    engine = SlotEngine(config)
    target_date = date(2024, 1, 2)
    slots = engine.ensure_slots_for_day(target_date)
    engine.record_commit(
        slot_id=slots[0].id,
        title="提交報表",
        notes=None,
        duration_minutes=30,
        links=[],
        projects=["研究"],
        tags=["doc"],
        created_at=datetime(2024, 1, 2, 9, 0, tzinfo=tz.gettz(config["timezone"])),
    )

    def fake_load_config(_):
        return config

    monkeypatch.setattr("dida.cli.commands.close_day.load_runtime_config", fake_load_config)
    monkeypatch.setattr("dida.cli.commands.close_day.prepare_logging", lambda *_: None)

    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "close-day",
            "--date",
            target_date.isoformat(),
            "--export",
            "md,csv",
        ],
    )

    assert result.exit_code == 0

    reports_dir = Path(config["data_directory"]) / "reports"
    md_path = reports_dir / "md" / f"{target_date.isoformat()}.md"
    csv_path = reports_dir / "csv" / f"{target_date.isoformat()}.csv"
    assert md_path.exists()
    assert csv_path.exists()
