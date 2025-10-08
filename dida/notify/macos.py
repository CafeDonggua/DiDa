"""macOS 通知封裝。"""

from __future__ import annotations

import shutil
import subprocess

from dida.notify.base import ConsoleNotifier


class MacOSNotifier(ConsoleNotifier):
    """透過 osascript 顯示通知，失敗時回退終端。"""

    def notify(self, title: str, message: str) -> None:
        if shutil.which("osascript"):
            script = f'display notification "{message}" with title "{title}"'
            subprocess.run(["osascript", "-e", script], check=False)
        else:
            super().notify(title, message)
