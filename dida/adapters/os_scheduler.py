"""作業系統排程指令產生工具。"""

from __future__ import annotations

import platform
from dataclasses import dataclass


@dataclass
class ScheduleInstructions:
    """排程建立與移除所需的指令說明。"""

    platform: str
    interval_minutes: int
    create: str
    remove: str
    notes: str


SUPPORTED_PLATFORMS = {"windows", "macos", "linux"}


def detect_platform() -> str:
    system = platform.system().lower()
    if "win" in system:
        return "windows"
    if system == "darwin":
        return "macos"
    return "linux"


def build_windows_instructions(interval_minutes: int) -> ScheduleInstructions:
    task_name = "DidaDaemon"
    create = (
        f'schtasks /Create /SC MINUTE /MO {interval_minutes} /TN "{task_name}" '
        '"/TR \"python -m dida.cli.main daemon start\"" /F'
    )
    remove = f'schtasks /Delete /TN "{task_name}" /F'
    notes = (
        "此指令會以目前使用者身分執行，建議在 PowerShell 以系統環境變數設定虛擬環境。"
    )
    return ScheduleInstructions("windows", interval_minutes, create, remove, notes)


def build_macos_instructions(interval_minutes: int) -> ScheduleInstructions:
    label = "com.example.dida"
    plist_path = "~/Library/LaunchAgents/com.example.dida.plist"
    create = "\n".join(
        [
            f"cat > {plist_path} <<'EOF'",
            "<?xml version=\"1.0\" encoding=\"UTF-8\"?>",
            "<!DOCTYPE plist PUBLIC \"-//Apple//DTD PLIST 1.0//EN\" \"http://www.apple.com/DTDs/PropertyList-1.0.dtd\">",
            "<plist version=\"1.0\">",
            "  <dict>",
            f"    <key>Label</key><string>{label}</string>",
            "    <key>ProgramArguments</key>",
            "    <array>",
            "      <string>/usr/bin/env</string>",
            "      <string>python</string>",
            "      <string>-m</string>",
            "      <string>dida.cli.main</string>",
            "      <string>daemon</string>",
            "      <string>start</string>",
            "    </array>",
            f"    <key>StartInterval</key><integer>{interval_minutes * 60}</integer>",
            "    <key>StandardOutPath</key><string>~/Library/Logs/dida-daemon.log</string>",
            "    <key>StandardErrorPath</key><string>~/Library/Logs/dida-daemon.log</string>",
            "  </dict>",
            "</plist>",
            "EOF",
            f"launchctl unload {plist_path} 2>/dev/null || true",
            f"launchctl load {plist_path}",
        ]
    )
    remove = f"launchctl unload {plist_path} && rm {plist_path}"
    notes = "若使用虛擬環境，請在 ProgramArguments 前加入完整路徑。"
    return ScheduleInstructions("macos", interval_minutes, create, remove, notes)


def build_linux_instructions(interval_minutes: int) -> ScheduleInstructions:
    service_name = "dida-daemon.service"
    timer_name = "dida-daemon.timer"
    config_dir = "~/.config/systemd/user"
    create = "\n".join(
        [
            f"mkdir -p {config_dir}",
            f"cat > {config_dir}/{service_name} <<'EOF'",
            "[Unit]",
            "Description=Dida Daemon",
            "[Service]",
            "Type=oneshot",
            "ExecStart=/usr/bin/env python -m dida.cli.main daemon start",
            "EOF",
            f"cat > {config_dir}/{timer_name} <<'EOF'",
            "[Unit]",
            "Description=Run Dida daemon every few minutes",
            "[Timer]",
            f"OnUnitActiveSec={interval_minutes}m",
            "Persistent=true",
            f"[Install]\nWantedBy=timers.target",
            "EOF",
            "systemctl --user daemon-reload",
            f"systemctl --user enable --now {timer_name}",
        ]
    )
    remove = (
        f"systemctl --user disable --now {timer_name} 2>/dev/null || true\n"
        f"rm -f {config_dir}/{service_name} {config_dir}/{timer_name}\n"
        "systemctl --user daemon-reload"
    )
    notes = "需啟用 systemd --user，若使用不同 shell 請調整 python 路徑。"
    return ScheduleInstructions("linux", interval_minutes, create, remove, notes)


def generate_instructions(platform_name: str | None = None, interval_minutes: int = 5) -> ScheduleInstructions:
    if platform_name is None:
        platform_name = detect_platform()

    name = platform_name.lower()
    if name not in SUPPORTED_PLATFORMS:
        raise ValueError(f"Unsupported platform: {platform_name}")

    interval_minutes = max(1, interval_minutes)

    if name == "windows":
        return build_windows_instructions(interval_minutes)
    if name == "macos":
        return build_macos_instructions(interval_minutes)
    return build_linux_instructions(interval_minutes)
