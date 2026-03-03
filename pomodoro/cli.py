import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

from .db import PomoDB
from .focus import SETUP_INSTRUCTIONS, check_shortcuts_exist
from .metrics import format_duration, show_metrics
from .timer import PomodoroTimer

console = Console()


@click.group()
def main():
    """Pomodoro timer with project tracking and macOS Focus mode."""
    pass


@main.command()
@click.argument("project", default="Focused Work")
@click.option("-d", "--duration", default=25, help="Duration in minutes (default: 25)")
@click.option("--no-focus", is_flag=True, help="Disable automatic Focus mode")
def start(project, duration, no_focus):
    """Start a pomodoro work session."""
    db = PomoDB()
    timer = PomodoroTimer(
        project,
        duration_minutes=duration,
        db=db,
        enable_focus_mode=not no_focus,
    )
    completed = timer.run()
    if completed:
        count = db.get_today_session_count()
        if count > 0 and count % 4 == 0:
            console.print(
                "[dim]Tip: You've done 4 sessions! Consider a long break: "
                "[bold]pomo break --long[/bold][/dim]"
            )
        else:
            console.print(
                "[dim]Tip: Take a short break: [bold]pomo break[/bold][/dim]"
            )
    db.close()


@main.command(name="break")
@click.option("--long", "is_long", is_flag=True, help="Long break (15 min)")
def break_cmd(is_long):
    """Start a break timer (5 min, or 15 min with --long)."""
    duration = 15 if is_long else 5
    db = PomoDB()
    timer = PomodoroTimer("Break", duration_minutes=duration, is_break=True, db=db)
    timer.run()
    db.close()


@main.command()
@click.argument("name")
def add(name):
    """Add a new project."""
    db = PomoDB()
    if db.add_project(name):
        console.print(f"[green]Added project:[/green] [bold cyan]{name}[/bold cyan]")
    else:
        console.print(
            f"[yellow]Project already exists:[/yellow] [bold cyan]{name}[/bold cyan]"
        )
    db.close()


@main.command()
def projects():
    """List all projects."""
    db = PomoDB()
    project_list = db.get_projects()

    if not project_list:
        console.print("[dim]No projects yet. Add one with: pomo add <name>[/dim]")
        db.close()
        return

    table = Table(show_header=True, header_style="bold")
    table.add_column("#", style="dim", justify="right")
    table.add_column("Project", style="cyan")
    table.add_column("Created", style="dim")
    table.add_column("Sessions", justify="right")
    table.add_column("Total Time", justify="right", style="green")

    for i, p in enumerate(project_list, 1):
        sessions = db.get_sessions(project_id=p["id"])
        total_minutes = sum(s["duration_minutes"] for s in sessions)
        table.add_row(
            str(i),
            p["name"],
            p["created_at"][:10] if p["created_at"] else "",
            str(len(sessions)),
            format_duration(total_minutes) if total_minutes > 0 else "-",
        )

    console.print()
    console.print(Panel(table, title="[bold]Projects[/bold]", padding=(1, 2)))
    console.print()
    db.close()


@main.command()
def metrics():
    """Show productivity metrics (today, this week, this month)."""
    db = PomoDB()
    show_metrics(db)
    db.close()


@main.command()
def setup():
    """Set up macOS Focus mode integration."""
    if check_shortcuts_exist():
        console.print("[green]Focus mode shortcuts are already configured![/green]")
    else:
        console.print(
            Panel(
                SETUP_INSTRUCTIONS.strip(),
                title="[bold]Focus Mode Setup[/bold]",
                border_style="yellow",
                padding=(1, 2),
            )
        )


if __name__ == "__main__":
    main()
