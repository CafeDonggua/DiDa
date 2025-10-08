"""Windows 通知封裝。"""

from __future__ import annotations

try:  # pragma: no cover
    from win10toast import ToastNotifier
except ImportError:  # pragma: no cover
    ToastNotifier = None  # type: ignore

from dida.notify.base import ConsoleNotifier


class WindowsNotifier(ConsoleNotifier):
    """使用 Windows toast 通知，若不可用則回退終端。"""

    def __init__(self) -> None:
        super().__init__()
        self._toast = ToastNotifier() if ToastNotifier else None

    def notify(self, title: str, message: str) -> None:
        if self._toast:
            self._toast.show_toast(title, message, duration=5, icon_path=None, threaded=True)
        else:
            super().notify(title, message)
