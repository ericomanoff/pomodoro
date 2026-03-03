from collections import defaultdict
from datetime import date, timedelta

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

from .db import PomoDB


def format_duration(minutes):
    """Format minutes into human-readable duration."""
    if minutes < 60:
        return f"{minutes}m"
    hours = minutes // 60
    mins = minutes % 60
    if mins == 0:
        return f"{hours}h"
    return f"{hours}h {mins}m"


def _build_table(sessions, title):
    """Build a metrics table from sessions."""
    by_project = defaultdict(lambda: {"count": 0, "minutes": 0})
    for s in sessions:
        name = s["project_name"]
        by_project[name]["count"] += 1
        by_project[name]["minutes"] += s["duration_minutes"]

    if not by_project:
        return Panel(
            Text("No sessions recorded", style="dim", justify="center"),
            title=f"[bold]{title}[/bold]",
            padding=(1, 2),
        )

    table = Table(
        show_header=True, header_style="bold", expand=True, show_edge=False
    )
    table.add_column("Project", style="cyan")
    table.add_column("Sessions", justify="right")
    table.add_column("Time", justify="right", style="green")

    total_count = 0
    total_minutes = 0
    for name, data in sorted(
        by_project.items(), key=lambda x: x[1]["minutes"], reverse=True
    ):
        table.add_row(name, str(data["count"]), format_duration(data["minutes"]))
        total_count += data["count"]
        total_minutes += data["minutes"]

    table.add_section()
    table.add_row(
        Text("Total", style="bold"),
        Text(str(total_count), style="bold"),
        Text(format_duration(total_minutes), style="bold green"),
    )

    return Panel(table, title=f"[bold]{title}[/bold]", padding=(1, 2))


def show_metrics(db=None):
    """Display metrics for today, this week, and this month."""
    db = db or PomoDB()
    console = Console()

    today = date.today()

    # Today
    today_str = today.strftime("%Y-%m-%d")
    tomorrow_str = (today + timedelta(days=1)).strftime("%Y-%m-%d")
    today_sessions = db.get_sessions(since=today_str, until=tomorrow_str)

    # This week (Monday start)
    week_start = today - timedelta(days=today.weekday())
    week_str = week_start.strftime("%Y-%m-%d")
    week_sessions = db.get_sessions(since=week_str)

    # This month
    month_start = today.replace(day=1)
    month_str = month_start.strftime("%Y-%m-%d")
    month_sessions = db.get_sessions(since=month_str)

    console.print()
    console.print(
        _build_table(today_sessions, f"Today \u2014 {today.strftime('%B %d')}")
    )
    console.print()
    console.print(
        _build_table(
            week_sessions,
            f"This Week \u2014 {week_start.strftime('%b %d')} to {today.strftime('%b %d')}",
        )
    )
    console.print()
    console.print(
        _build_table(
            month_sessions, f"This Month \u2014 {today.strftime('%B %Y')}"
        )
    )
    console.print()
