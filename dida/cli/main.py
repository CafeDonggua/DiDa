"""Dida CLI 入口點。"""

from __future__ import annotations

import typer

from dida import __version__
from dida.cli.commands import close_day
from dida.cli.commands import commit as commit_cmd
from dida.cli.commands import daemon
from dida.cli.commands import export as export_cmd
from dida.cli.commands import retro_fill
from dida.cli.commands import schedule as schedule_cmd
from dida.cli.commands import slots as slots_cmd
from dida.cli.commands import timeline as timeline_cmd
from dida.cli.commands import tree as tree_cmd


app = typer.Typer(
    help="Dida：固定時間槽工作紀錄與日結算工具。",
    rich_markup_mode="rich",
)

app.add_typer(daemon.app, name="daemon")
app.add_typer(slots_cmd.app, name="slots")
commit_cmd.register(app)
retro_fill.register(app)
timeline_cmd.register(app)
tree_cmd.register(app)
close_day.register(app)
export_cmd.register(app)
app.add_typer(schedule_cmd.app, name="schedule")


@app.callback()
def main(
    version: bool = typer.Option(
        False,
        "--version",
        help="顯示 Dida 版本資訊並離開。",
    ),
) -> None:
    """共用的頂層選項。"""
    if version:
        typer.echo(f"Dida {__version__}")
        raise typer.Exit()


def run() -> None:
    """供外部呼叫的執行函式。"""
    app()


if __name__ == "__main__":
    run()
