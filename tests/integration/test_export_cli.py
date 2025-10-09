"""整合測試：export 指令。"""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from dateutil import tz
from typer.testing import CliRunner

from dida.cli.main import app
from dida.scheduler.slot_engine import SlotEngine
from dida.storage.engine import init_db


def test_export_command_creates_files(monkeypatch, base_config, temp_db_path, tmp_path):
    config = base_config.copy()
    init_db(temp_db_path)
    engine = SlotEngine(config)

    target_date = date(2024, 1, 2)
    slots = engine.ensure_slots_for_day(target_date)
    engine.record_commit(
        slot_id=slots[0].id,
        title="設計討論",
        notes="調整模組邏輯",
        duration_minutes=30,
        links=[],
        projects=["開發"],
        tags=["design"],
        created_at=datetime(2024, 1, 2, 9, 0, tzinfo=tz.gettz(config["timezone"])),
    )

    def fake_load_config(_):
        return config

    monkeypatch.setattr("dida.cli.commands.export.load_runtime_config", fake_load_config)
    monkeypatch.setattr("dida.cli.commands.export.prepare_logging", lambda *_: None)

    runner = CliRunner()
    output_dir = tmp_path / "reports"
    result = runner.invoke(
        app,
        [
            "export",
            "--start",
            "2024-01-02",
            "--format",
            "md,csv",
            "--output",
            str(output_dir),
        ],
    )

    assert result.exit_code == 0
    assert "已匯出 2 個檔案" in result.stdout
    assert Path(output_dir, "2024-01-02.md").exists()
    assert Path(output_dir, "2024-01-02.csv").exists()
