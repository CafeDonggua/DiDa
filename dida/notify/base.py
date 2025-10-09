"""通知抽象層。"""

from __future__ import annotations

import logging
import platform
from typing import Protocol

from dida.models.slot import Slot, SlotStatus
from dida.utils.time import to_local


class Notifier(Protocol):
    """通知介面的協定。"""

    def notify(self, title: str, message: str) -> None:
        """發送通知。"""


class ConsoleNotifier:
    """終端備援通知。"""

    def __init__(self) -> None:
        self.logger = logging.getLogger("dida.notify")

    def notify(self, title: str, message: str) -> None:
        self.logger.info("%s - %s", title, message)


def get_notifier() -> Notifier:
    """依平台取得合適的通知實作。"""
    system = platform.system().lower()
    try:
        if system == "windows":
            from dida.notify.windows import WindowsNotifier

            return WindowsNotifier()
        if system == "darwin":
            from dida.notify.macos import MacOSNotifier

            return MacOSNotifier()
        if system == "linux":
            from dida.notify.linux import LinuxNotifier

            return LinuxNotifier()
    except Exception:  # pragma: no cover - 若初始化失敗改用備援
        return ConsoleNotifier()
    return ConsoleNotifier()


def format_pending_slots(slots: list[Slot], timezone_name: str) -> str:
    """產生待補時段摘要文字。"""
    if not slots:
        return "目前無待補時段。"
    lines = ["待補時段清單："]
    for slot in sorted(slots, key=lambda s: s.start_utc):
        local = to_local(slot.start_utc, timezone_name)
        if slot.status is SlotStatus.MISSED:
            status = "逾時"
        elif slot.status is SlotStatus.EMPTY:
            status = "空槽"
        else:
            status = slot.status.value
        lines.append(f"- {local.strftime('%Y-%m-%d %H:%M')} [{status}]")
    return "\n".join(lines)


def format_backlog_summary(count: int) -> str:
    """生成隔日集中提醒的摘要訊息。"""
    if count <= 0:
        return "所有時間槽皆已完成，辛苦了！"
    return f"尚有 {count} 個時間槽待補登，請盡速完成。"
