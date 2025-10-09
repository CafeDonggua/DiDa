"""CLI 工具測試。"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from dida.cli.utils import load_runtime_config


def test_load_runtime_config_initializes_database(tmp_path):
    data_dir = tmp_path / "dida-data"
    config_path = tmp_path / "dida.toml"
    db_path = data_dir / "dida.sqlite"
    log_path = data_dir / "dida.log"

    config_path.write_text(
        "\n".join(
            [
                'work_hours_start = "09:00"',
                'work_hours_end = "17:00"',
                "slot_minutes = 30",
                "grace_minutes = 5",
                'timezone = "Asia/Taipei"',
                f'data_directory = "{data_dir}"',
                f'database_path = "{db_path}"',
                f'log_path = "{log_path}"',
            ]
        ),
        encoding="utf-8",
    )

    config = load_runtime_config(str(config_path))

    assert Path(config["database_path"]).exists()
    connection = sqlite3.connect(config["database_path"])
    try:
        cursor = connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='slot'"
        )
        assert cursor.fetchone() is not None
    finally:
        connection.close()

    assert Path(config["log_path"]).parent.exists()
