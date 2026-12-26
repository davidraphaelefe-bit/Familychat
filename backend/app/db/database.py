from datetime import datetime

import aiosqlite

from app.core.config import get_settings


def _sqlite_path() -> str:
    url = get_settings().database_url
    # supports sqlite+aiosqlite:///./app.db or sqlite+aiosqlite:///C:/path/app.db
    prefix = "sqlite+aiosqlite:///"
    if url.startswith(prefix):
        return url[len(prefix):]
    if url.startswith("sqlite:///"):
        return url[len("sqlite:///"):]
    return "app.db"


async def get_db() -> aiosqlite.Connection:
    db = await aiosqlite.connect(_sqlite_path())
    db.row_factory = aiosqlite.Row
    await db.execute("PRAGMA foreign_keys = ON;")
    return db


async def init_db() -> None:
    db = await get_db()
    try:
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                email TEXT NOT NULL UNIQUE,
                username TEXT NOT NULL UNIQUE,
                phone TEXT NOT NULL,
                country TEXT,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        await db.execute(
            """
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                room_id TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                content TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
            );
            """
        )
        await db.execute("CREATE INDEX IF NOT EXISTS idx_messages_room_created ON messages(room_id, created_at);")
        await db.commit()
    finally:
        await db.close()


def utc_now_iso() -> str:
    return datetime.utcnow().isoformat() + "Z"
