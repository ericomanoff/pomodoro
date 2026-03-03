import platform
import shutil
import subprocess


def _try_shortcuts(action):
    """Try to control Focus via macOS Shortcuts."""
    shortcut_name = f"Pomodoro Focus {action}"
    try:
        result = subprocess.run(
            ["shortcuts", "run", shortcut_name],
            capture_output=True,
            text=True,
            timeout=10,
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return False


def _try_defaults(enable):
    """Try legacy DND via defaults (macOS 12-13)."""
    try:
        value = "true" if enable else "false"
        subprocess.run(
            [
                "defaults",
                "-currentHost",
                "write",
                "com.apple.notificationcenterui",
                "doNotDisturb",
                "-boolean",
                value,
            ],
            capture_output=True,
            timeout=5,
        )
        if enable:
            from datetime import datetime, timezone

            now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S +0000")
            subprocess.run(
                [
                    "defaults",
                    "-currentHost",
                    "write",
                    "com.apple.notificationcenterui",
                    "doNotDisturbDate",
                    "-date",
                    now,
                ],
                capture_output=True,
                timeout=5,
            )
        subprocess.run(
            ["killall", "NotificationCenter"],
            capture_output=True,
            timeout=5,
        )
        return True
    except Exception:
        return False


def enable_focus():
    """Enable Focus mode. Returns True if successful."""
    if platform.system() != "Darwin":
        return False
    if _try_shortcuts("On"):
        return True
    return _try_defaults(True)


def disable_focus():
    """Disable Focus mode. Returns True if successful."""
    if platform.system() != "Darwin":
        return False
    if _try_shortcuts("Off"):
        return True
    return _try_defaults(False)


def check_shortcuts_exist():
    """Check if the Pomodoro Focus shortcuts exist."""
    if not shutil.which("shortcuts"):
        return False
    try:
        result = subprocess.run(
            ["shortcuts", "list"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        output = result.stdout
        return "Pomodoro Focus On" in output and "Pomodoro Focus Off" in output
    except Exception:
        return False


SETUP_INSTRUCTIONS = """
To enable automatic Focus mode, create two Shortcuts in the Shortcuts app:

1. Open the Shortcuts app (Cmd+Space, type "Shortcuts")

2. Create shortcut "Pomodoro Focus On":
   - Click + to create a new shortcut
   - Name it exactly: Pomodoro Focus On
   - Add action: "Set Focus"
   - Configure: Turn Do Not Disturb ON

3. Create shortcut "Pomodoro Focus Off":
   - Click + to create a new shortcut
   - Name it exactly: Pomodoro Focus Off
   - Add action: "Set Focus"
   - Configure: Turn Do Not Disturb OFF

Once created, pomodoro will automatically toggle Focus mode.
"""
