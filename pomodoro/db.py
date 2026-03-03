import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

DB_PATH = Path.home() / ".pomodoro" / "pomodoro.db"


class PomoDB:
    def __init__(self):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(DB_PATH))
        self.conn.row_factory = sqlite3.Row
        self._init_db()

    def _init_db(self):
        self.conn.executescript("""
            CREATE TABLE IF NOT EXISTS projects (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT UNIQUE NOT NULL,
                created_at TEXT DEFAULT (datetime('now', 'localtime'))
            );
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id INTEGER NOT NULL,
                duration_minutes INTEGER NOT NULL,
                session_type TEXT NOT NULL DEFAULT 'work',
                started_at TEXT NOT NULL,
                completed_at TEXT,
                completed INTEGER DEFAULT 0,
                FOREIGN KEY (project_id) REFERENCES projects(id)
            );
        """)
        self.conn.execute(
            "INSERT OR IGNORE INTO projects (name) VALUES (?)",
            ("Focused Work",),
        )
        self.conn.commit()

    def add_project(self, name):
        try:
            self.conn.execute("INSERT INTO projects (name) VALUES (?)", (name,))
            self.conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def get_projects(self):
        return self.conn.execute(
            "SELECT * FROM projects ORDER BY name"
        ).fetchall()

    def get_project_by_name(self, name):
        return self.conn.execute(
            "SELECT * FROM projects WHERE name = ?", (name,)
        ).fetchone()

    def get_or_create_project(self, name):
        project = self.get_project_by_name(name)
        if not project:
            self.add_project(name)
            project = self.get_project_by_name(name)
        return project

    def start_session(self, project_name, duration_minutes, session_type="work"):
        project = self.get_or_create_project(project_name)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor = self.conn.execute(
            "INSERT INTO sessions (project_id, duration_minutes, session_type, started_at) VALUES (?, ?, ?, ?)",
            (project["id"], duration_minutes, session_type, now),
        )
        self.conn.commit()
        return cursor.lastrowid

    def complete_session(self, session_id):
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.conn.execute(
            "UPDATE sessions SET completed = 1, completed_at = ? WHERE id = ?",
            (now, session_id),
        )
        self.conn.commit()

    def cancel_session(self, session_id):
        self.conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
        self.conn.commit()

    def get_sessions(self, since=None, until=None, project_id=None):
        query = (
            "SELECT s.*, p.name as project_name FROM sessions s "
            "JOIN projects p ON s.project_id = p.id "
            "WHERE s.completed = 1 AND s.session_type = 'work'"
        )
        params = []
        if since:
            query += " AND s.started_at >= ?"
            params.append(since)
        if until:
            query += " AND s.started_at < ?"
            params.append(until)
        if project_id:
            query += " AND s.project_id = ?"
            params.append(project_id)
        query += " ORDER BY s.started_at DESC"
        return self.conn.execute(query, params).fetchall()

    def get_today_session_count(self, project_name=None):
        today = date.today().strftime("%Y-%m-%d")
        query = (
            "SELECT COUNT(*) FROM sessions s "
            "JOIN projects p ON s.project_id = p.id "
            "WHERE s.completed = 1 AND s.session_type = 'work' AND s.started_at >= ?"
        )
        params = [today]
        if project_name:
            query += " AND p.name = ?"
            params.append(project_name)
        return self.conn.execute(query, params).fetchone()[0]

    def close(self):
        self.conn.close()
