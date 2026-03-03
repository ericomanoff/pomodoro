# pomodoro-timer

A terminal Pomodoro timer with project tracking, productivity metrics, and macOS Focus mode integration.

## Install

```
pip install pomodoro-timer
```

## Usage

### Start a work session

```
pomo start                    # 25-minute session (default project: "Focused Work")
pomo start "My Project"       # 25-minute session for a specific project
pomo start "My Project" -d 50 # Custom duration in minutes
pomo start --no-focus         # Disable automatic Focus mode
```

### Take a break

```
pomo break          # 5-minute break
pomo break --long   # 15-minute break
```

### Manage projects

```
pomo add "Project Name"   # Add a new project
pomo projects             # List all projects with session counts
```

### View metrics

```
pomo metrics   # Show sessions and time for today, this week, and this month
```

### Controls during a session

- **Space** — pause / resume
- **q** — quit session

## macOS Focus Mode

Pomodoro can automatically enable Do Not Disturb during work sessions. Run `pomo setup` to configure the required Shortcuts:

1. Open the **Shortcuts** app
2. Create a shortcut named exactly **"Pomodoro Focus On"** — add a "Set Focus" action, set Do Not Disturb **ON**
3. Create a shortcut named exactly **"Pomodoro Focus Off"** — add a "Set Focus" action, set Do Not Disturb **OFF**

Once configured, Focus mode toggles automatically when you start and finish a session.

## Data

Session data is stored in `~/.pomodoro/pomodoro.db` (SQLite).

## License

MIT
