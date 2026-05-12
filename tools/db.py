"""SQLite schema and helpers for tg-news-plugin.

Status flow: pending_notify → shown
"""

import os
import sqlite3
from pathlib import Path

DB_PATH = Path(os.environ.get("TG_NEWS_DB", Path(__file__).parent / "tg_news.db"))

_SCHEMA = """
CREATE TABLE IF NOT EXISTS messages (
    pk              TEXT PRIMARY KEY,   -- "{chat}:{msg_id}"
    chat            TEXT NOT NULL,
    msg_id          INTEGER NOT NULL,
    sender          TEXT,
    date            TEXT NOT NULL,
    text            TEXT,
    score           INTEGER,
    has_media       INTEGER DEFAULT 0,
    reactions_total INTEGER DEFAULT 0,
    urls            TEXT DEFAULT '[]',  -- JSON array
    status          TEXT NOT NULL DEFAULT 'pending_notify',
    saved_at        TEXT NOT NULL DEFAULT (datetime('now')),
    shown_at        TEXT
);

CREATE TABLE IF NOT EXISTS fetch_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    fetched_at      TEXT NOT NULL DEFAULT (datetime('now')),
    messages_fetched INTEGER NOT NULL DEFAULT 0,
    messages_saved   INTEGER NOT NULL DEFAULT 0
);
"""


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_conn() as conn:
        conn.executescript(_SCHEMA)


def upsert_message(
    chat: str,
    msg_id: int,
    sender: str,
    date: str,
    text: str,
    score: int | None,
    has_media: bool,
    reactions_total: int,
    urls: str,
) -> bool:
    """Insert or update message. Returns True if newly inserted."""
    pk = f"{chat}:{msg_id}"
    with get_conn() as conn:
        existing = conn.execute(
            "SELECT pk FROM messages WHERE pk = ?", (pk,)
        ).fetchone()

        if existing:
            conn.execute(
                """UPDATE messages
                   SET sender=?, date=?, text=?, score=?, has_media=?,
                       reactions_total=?, urls=?
                   WHERE pk=?""",
                (sender, date, text, score, int(has_media), reactions_total, urls, pk),
            )
            return False
        else:
            conn.execute(
                """INSERT INTO messages
                   (pk, chat, msg_id, sender, date, text, score, has_media,
                    reactions_total, urls, status)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending_notify')""",
                (pk, chat, msg_id, sender, date, text, score,
                 int(has_media), reactions_total, urls),
            )
            return True


def get_pending(limit: int = 20) -> list[dict]:
    with get_conn() as conn:
        rows = conn.execute(
            """SELECT pk, chat, msg_id, sender, date, text, score,
                      has_media, reactions_total, urls
               FROM messages WHERE status = 'pending_notify'
               ORDER BY COALESCE(score, 0) DESC, date DESC
               LIMIT ?""",
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]


def mark_shown(pk: str) -> None:
    with get_conn() as conn:
        conn.execute(
            "UPDATE messages SET status='shown', shown_at=datetime('now') WHERE pk=?",
            (pk,),
        )


def log_fetch(messages_fetched: int, messages_saved: int) -> None:
    with get_conn() as conn:
        conn.execute(
            "INSERT INTO fetch_log (messages_fetched, messages_saved) VALUES (?, ?)",
            (messages_fetched, messages_saved),
        )


def get_last_fetch() -> dict | None:
    with get_conn() as conn:
        row = conn.execute(
            "SELECT fetched_at, messages_fetched, messages_saved FROM fetch_log ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return dict(row) if row else None


def get_stats() -> dict:
    with get_conn() as conn:
        total = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
        pending = conn.execute(
            "SELECT COUNT(*) FROM messages WHERE status='pending_notify'"
        ).fetchone()[0]
        shown = conn.execute(
            "SELECT COUNT(*) FROM messages WHERE status='shown'"
        ).fetchone()[0]
        by_chat = conn.execute(
            "SELECT chat, COUNT(*) as cnt FROM messages GROUP BY chat"
        ).fetchall()
        last_fetch = get_last_fetch()

        return {
            "total": total,
            "pending_notify": pending,
            "shown": shown,
            "by_chat": {row["chat"]: row["cnt"] for row in by_chat},
            "last_fetch": last_fetch,
        }


if __name__ == "__main__":
    init_db()
    print(f"Database initialized at {DB_PATH}")
