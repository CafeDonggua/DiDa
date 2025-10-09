"""OS 排程指令產生測試。"""

from __future__ import annotations

from dida.adapters.os_scheduler import (
    build_linux_instructions,
    build_macos_instructions,
    build_windows_instructions,
    generate_instructions,
)


def test_generate_instructions_detects_platform(monkeypatch):
    monkeypatch.setattr("dida.adapters.os_scheduler.detect_platform", lambda: "windows")
    info = generate_instructions(None, 10)
    assert info.platform == "windows"
    assert "schtasks" in info.create


def test_build_windows_instructions_contains_task_name():
    info = build_windows_instructions(5)
    assert "schtasks" in info.create
    assert info.interval_minutes == 5


def test_build_macos_instructions_contains_launchctl():
    info = build_macos_instructions(3)
    assert "launchctl" in info.create
    assert "StartInterval" in info.create


def test_build_linux_instructions_contains_systemctl():
    info = build_linux_instructions(7)
    assert "systemctl" in info.create
    assert "OnUnitActiveSec=7m" in info.create
