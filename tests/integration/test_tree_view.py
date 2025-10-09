"""tree 視圖整合與資料轉換測試。"""

from __future__ import annotations

from datetime import date, datetime

import pytest
from dateutil import tz
from typer.testing import CliRunner
from textual.widgets import Tree

from dida.cli.main import app
from dida.scheduler.slot_engine import SlotEngine
from dida.storage.engine import init_db
from dida.tui.tree_view import TreeApp

from dida.tui.widgets import ProjectCommitRecord, build_project_tree


def test_build_project_tree_groups_by_project_and_date():
    records = [
        ProjectCommitRecord(
            project="研究",
            commit_date=date(2024, 1, 1),
            commit_title="文獻整理",
            duration_min=30,
            tags=["research"],
        ),
        ProjectCommitRecord(
            project="研究",
            commit_date=date(2024, 1, 1),
            commit_title="整理補登",
            duration_min=15,
            tags=["retro"],
        ),
        ProjectCommitRecord(
            project="開發",
            commit_date=date(2024, 1, 2),
            commit_title="撰寫 CLI",
            duration_min=45,
            tags=["code"],
        ),
    ]

    tree = build_project_tree(records)

    assert len(tree) == 2  # 兩個專案
    research_node = next(node for node in tree if node.name == "研究")
    assert research_node.total_duration == 45
    day_node = research_node.children[0]
    assert day_node.name == "2024-01-01"
    commit_titles = [child.name for child in day_node.children]
    assert "文獻整理" in commit_titles
    assert "整理補登" in commit_titles


def test_tree_cli_filters_by_project(monkeypatch, base_config, temp_db_path):
    """CLI tree 指令應依專案與日期篩選資料。"""
    config = base_config.copy()
    init_db(temp_db_path)
    engine = SlotEngine(config)

    day = date(2024, 1, 1)
    slots = engine.ensure_slots_for_day(day)

    engine.record_commit(
        slot_id=slots[0].id,
        title="整理文獻",
        notes=None,
        duration_minutes=30,
        links=[],
        projects=["研究"],
        tags=["doc"],
        created_at=datetime(2024, 1, 1, 10, 0, tzinfo=tz.gettz(config["timezone"])),
    )
    engine.record_commit(
        slot_id=slots[1].id,
        title="實作 CLI",
        notes=None,
        duration_minutes=30,
        links=[],
        projects=["開發"],
        tags=["code"],
        created_at=datetime(2024, 1, 1, 11, 0, tzinfo=tz.gettz(config["timezone"])),
    )

    def fake_load_config(_path):
        return config

    monkeypatch.setattr("dida.cli.commands.tree.load_runtime_config", fake_load_config)
    monkeypatch.setattr("dida.cli.commands.tree.prepare_logging", lambda *_: None)

    runner = CliRunner()
    result = runner.invoke(
        app,
        [
            "tree",
            "--since",
            "2024-01-01",
            "--project",
            "研究",
        ],
    )

    assert result.exit_code == 0
    output = result.stdout
    assert "專案：研究（30 分）" in output
    assert "整理文獻" in output
    assert "實作 CLI" not in output  # 被專案篩選排除


@pytest.mark.asyncio
async def test_tree_tui_displays_hierarchy():
    records = [
        ProjectCommitRecord(
            project="研究",
            commit_date=date(2024, 1, 1),
            commit_title="整理文獻",
            duration_min=30,
            tags=["doc"],
        ),
        ProjectCommitRecord(
            project="研究",
            commit_date=date(2024, 1, 2),
            commit_title="補登資料",
            duration_min=20,
            tags=["retro"],
        ),
    ]
    nodes = build_project_tree(records)

    async with TreeApp(nodes).run_test() as pilot:
        tree = pilot.app.query_one(Tree)
        root_children = [child.label.plain for child in tree.root.children]
        assert any("研究（50 分）" in label for label in root_children)

        project_node = tree.root.children[0]
        day_labels = [child.label.plain for child in project_node.children]
        assert any("2024-01-01" in label for label in day_labels)
        assert any("2024-01-02" in label for label in day_labels)
