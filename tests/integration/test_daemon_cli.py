"""整合測試：daemon 指令。"""

from __future__ import annotations

from typer.testing import CliRunner

from dida.cli.main import app


def test_daemon_start_stop(monkeypatch, base_config):
    runner = CliRunner()
    calls: dict[str, object] = {}

    def fake_load_config(*args, **kwargs):
        return base_config.copy()

    class DummyDaemon:
        def __init__(self, config):
            calls["config"] = config
            self._running = False

        def start(self):
            self._running = True
            calls["started"] = True

        def stop(self):
            self._running = False
            calls["stopped"] = True

        def status(self) -> str:
            return "running" if self._running else "stopped"

    monkeypatch.setattr("dida.cli.commands.daemon.load_runtime_config", fake_load_config)
    monkeypatch.setattr("dida.cli.commands.daemon.DidaDaemon", DummyDaemon)

    result_start = runner.invoke(app, ["daemon", "start", "--no-block"])
    assert result_start.exit_code == 0
    assert "守護程式已啟動" in result_start.stdout
    assert calls.get("started") is True

    result_status = runner.invoke(app, ["daemon", "status"])
    assert result_status.exit_code == 0
    assert "目前狀態：running" in result_status.stdout

    result_stop = runner.invoke(app, ["daemon", "stop"])
    assert result_stop.exit_code == 0
    assert "守護程式已停止" in result_stop.stdout
    assert calls.get("stopped") is True
