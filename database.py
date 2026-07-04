"""
Simple SQLite persistence layer for the game bot.

We persist two things:
1. Scores - per chat, per user, running point totals (survives restarts).
2. Active game state - so an in-progress Hangman/Emoji round survives a
   bot restart instead of silently vanishing on your players.

Everything else (the in-memory "is a game running right now" check) is
kept in a Python dict for speed, but every mutation is also written
through to SQLite so a restart can rebuild that dict from disk.
"""

import sqlite3
import json
import threading
from pathlib import Path
from contextlib import contextmanager

DB_PATH = Path(__file__).parent / "data" / "bot.db"
DB_PATH.parent.mkdir(exist_ok=True)

_lock = threading.Lock()


def _connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


@contextmanager
def get_conn():
    """Thread-safe connection context manager."""
    with _lock:
        conn = _connect()
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()


def init_db():
    with get_conn() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS scores (
                chat_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT,
                points INTEGER NOT NULL DEFAULT 0,
                PRIMARY KEY (chat_id, user_id)
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS active_games (
                chat_id INTEGER PRIMARY KEY,
                game_type TEXT NOT NULL,
                state_json TEXT NOT NULL
            )
        """)


# ---------- Scores ----------

def add_points(chat_id: int, user_id: int, username: str, points: int):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO scores (chat_id, user_id, username, points)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(chat_id, user_id) DO UPDATE SET
                points = points + excluded.points,
                username = excluded.username
        """, (chat_id, user_id, username, points))


def get_leaderboard(chat_id: int, limit: int = 10):
    with get_conn() as conn:
        rows = conn.execute("""
            SELECT username, points FROM scores
            WHERE chat_id = ? AND points > 0
            ORDER BY points DESC
            LIMIT ?
        """, (chat_id, limit)).fetchall()
        return [(r["username"], r["points"]) for r in rows]


# ---------- Active game state (survives restarts) ----------

def save_game_state(chat_id: int, game_type: str, state: dict):
    with get_conn() as conn:
        conn.execute("""
            INSERT INTO active_games (chat_id, game_type, state_json)
            VALUES (?, ?, ?)
            ON CONFLICT(chat_id) DO UPDATE SET
                game_type = excluded.game_type,
                state_json = excluded.state_json
        """, (chat_id, game_type, json.dumps(state)))


def load_all_game_states():
    """Used on startup to rebuild in-memory game state after a restart."""
    with get_conn() as conn:
        rows = conn.execute("SELECT chat_id, game_type, state_json FROM active_games").fetchall()
        return [(r["chat_id"], r["game_type"], json.loads(r["state_json"])) for r in rows]


def clear_game_state(chat_id: int):
    with get_conn() as conn:
        conn.execute("DELETE FROM active_games WHERE chat_id = ?", (chat_id,))
