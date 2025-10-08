"""Linux 通知封裝。"""

from __future__ import annotations

import shutil
import subprocess

from dida.notify.base import ConsoleNotifier


class LinuxNotifier(ConsoleNotifier):
    """優先使用 notify-send，否則寫入終端。"""

    def notify(self, title: str, message: str) -> None:
        if shutil.which("notify-send"):
            subprocess.run(["notify-send", title, message], check=False)
        else:
            super().notify(title, message)
