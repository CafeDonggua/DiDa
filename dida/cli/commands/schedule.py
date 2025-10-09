"""schedule 指令：協助產生 OS 排程設定。"""

from __future__ import annotations

import typer

from dida.adapters.os_scheduler import SUPPORTED_PLATFORMS, generate_instructions


app = typer.Typer(help="產生各作業系統的排程設定。")


@app.command("generate")
def generate_schedule(  # noqa: D401
    platform_name: str = typer.Option(
        "auto",
        "--platform",
        "-p",
        help="指定目標平台（windows/macos/linux），預設會自動偵測。",
    ),
    interval: int = typer.Option(5, "--interval", "-i", help="排程間隔（分鐘）"),
) -> None:
    """輸出建立與移除排程的指示。"""

    selected = None if platform_name == "auto" else platform_name
    try:
        instructions = generate_instructions(selected, interval)
    except ValueError as exc:
        valid = ", ".join(sorted(SUPPORTED_PLATFORMS))
        typer.secho(f"不支援的作業系統：{platform_name}。請使用：{valid}", fg=typer.colors.RED)
        raise typer.Exit(code=1) from exc

    typer.echo(f"平台：{instructions.platform}")
    typer.echo(f"執行頻率：每 {instructions.interval_minutes} 分鐘")
    typer.echo("")
    typer.secho("建立排程：", fg=typer.colors.GREEN)
    typer.echo(instructions.create)
    typer.echo("")
    typer.secho("移除排程：", fg=typer.colors.YELLOW)
    typer.echo(instructions.remove)
    if instructions.notes:
        typer.echo("")
        typer.echo(f"注意事項：{instructions.notes}")
