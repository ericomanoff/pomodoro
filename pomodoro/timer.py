import select
import subprocess
import sys
import termios
import time
import tty
from contextlib import contextmanager

from rich.align import Align
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.progress_bar import ProgressBar
from rich.table import Table
from rich.text import Text

from .db import PomoDB
from .focus import disable_focus, enable_focus


@contextmanager
def raw_terminal():
    """Set terminal to cbreak mode for key capture."""
    if not sys.stdin.isatty():
        yield
        return
    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        yield
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)


def get_key():
    """Non-blocking key read."""
    if not sys.stdin.isatty():
        return None
    if select.select([sys.stdin], [], [], 0.0)[0]:
        return sys.stdin.read(1)
    return None


class PomodoroTimer:
    def __init__(
        self,
        project_name,
        duration_minutes=25,
        is_break=False,
        db=None,
        enable_focus_mode=True,
    ):
        self.project_name = project_name
        self.duration = duration_minutes * 60
        self.remaining = self.duration
        self.is_break = is_break
        self.db = db or PomoDB()
        self.running = False
        self.paused = False
        self.completed = False
        self.focus_active = False
        self.enable_focus_mode = enable_focus_mode
        self.today_count = self.db.get_today_session_count()
        self.session_id = None

    def render(self):
        minutes = max(0, int(self.remaining) // 60)
        seconds = max(0, int(self.remaining) % 60)
        time_str = f"{minutes:02d}:{seconds:02d}"
        progress = max(0.0, min(1.0, 1 - (self.remaining / self.duration)))

        rows = Table.grid(padding=(0, 0))
        rows.add_column(justify="center", min_width=44)

        # Project / break label
        if self.is_break:
            rows.add_row(Text("Take a break", style="bold blue"))
        else:
            rows.add_row(Text(self.project_name, style="bold cyan"))
        rows.add_row("")

        # Timer color
        if self.paused:
            style = "bold yellow"
        elif self.remaining < 60 and not self.is_break:
            style = "bold red"
        elif self.is_break:
            style = "bold blue"
        else:
            style = "bold green"

        rows.add_row(Text(time_str, style=style, justify="center"))
        rows.add_row("")

        # Progress bar
        bar_style = "blue" if self.is_break else "green"
        bar = ProgressBar(
            total=100,
            completed=int(progress * 100),
            width=40,
            complete_style=bar_style,
        )
        rows.add_row(bar)
        rows.add_row("")

        # Status line
        parts = []
        if not self.is_break:
            parts.append(f"Session {self.today_count + 1} today")
        if self.paused:
            parts.append("PAUSED")
        elif self.focus_active:
            parts.append("Focus ON")
        rows.add_row(Text(" \u00b7 ".join(parts), style="dim"))
        rows.add_row("")

        # Controls
        if self.paused:
            ctrl = "[space] resume  [q] quit"
        else:
            ctrl = "[space] pause  [q] quit"
        rows.add_row(Text(ctrl, style="dim italic"))

        title = "Break" if self.is_break else "Pomodoro"
        border = "blue" if self.is_break else "red"

        return Panel(
            Align.center(rows),
            title=f"[bold]{title}[/bold]",
            border_style=border,
            padding=(1, 2),
        )

    def notify(self):
        """Send completion notification with sound."""
        if self.is_break:
            msg = "Break is over! Time to focus."
            title = "Break Complete"
        else:
            msg = f"Pomodoro complete! ({self.project_name})"
            title = "Pomodoro Complete"

        try:
            subprocess.Popen(
                ["afplay", "/System/Library/Sounds/Glass.aiff"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass

        try:
            subprocess.run(
                [
                    "osascript",
                    "-e",
                    f'display notification "{msg}" with title "{title}" sound name "Glass"',
                ],
                capture_output=True,
                timeout=5,
            )
        except Exception:
            pass

    def run(self):
        console = Console()
        session_type = "break" if self.is_break else "work"
        self.session_id = self.db.start_session(
            self.project_name, int(self.duration / 60), session_type
        )

        # Enable focus mode for work sessions
        if not self.is_break and self.enable_focus_mode:
            self.focus_active = enable_focus()

        self.running = True
        last_tick = time.monotonic()

        try:
            with raw_terminal():
                with Live(
                    self.render(),
                    refresh_per_second=4,
                    console=console,
                    transient=True,
                ) as live:
                    while self.remaining > 0 and self.running:
                        now = time.monotonic()
                        if not self.paused:
                            self.remaining -= now - last_tick
                        last_tick = now

                        key = get_key()
                        if key == "q":
                            self.running = False
                        elif key in (" ", "p"):
                            self.paused = not self.paused

                        live.update(self.render())
                        time.sleep(0.1)
        except KeyboardInterrupt:
            self.running = False

        # Disable focus mode
        if self.focus_active:
            disable_focus()
            self.focus_active = False

        if self.remaining <= 0:
            self.completed = True
            self.db.complete_session(self.session_id)
            self.notify()
            console.print()
            if self.is_break:
                console.print(
                    "[bold blue]Break complete![/bold blue] Ready to focus again."
                )
            else:
                console.print(
                    f"[bold green]Pomodoro complete![/bold green] "
                    f"Great work on [cyan]{self.project_name}[/cyan]."
                )
                count = self.db.get_today_session_count()
                console.print(f"[dim]Sessions today: {count}[/dim]")
        else:
            self.db.cancel_session(self.session_id)
            console.print()
            console.print("[yellow]Session cancelled.[/yellow]")

        return self.completed
