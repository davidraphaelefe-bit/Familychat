from typing import List, Dict, Any

from app.db.database import get_db, utc_now_iso


async def save_message(*, room_id: str, user_id: int, username: str, content: str) -> Dict[str, Any]:
    db = await get_db()
    try:
        created_at = utc_now_iso()
        cursor = await db.execute(
            """
            INSERT INTO messages (room_id, user_id, username, content, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (room_id, user_id, username, content, created_at),
        )
        await db.commit()
        return {
            "id": cursor.lastrowid,
            "room_id": room_id,
            "user_id": user_id,
            "username": username,
            "content": content,
            "created_at": created_at,
        }
    finally:
        await db.close()


async def list_recent_messages(room_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    db = await get_db()
    try:
        rows = await (
            await db.execute(
                """
                SELECT id, room_id, user_id, username, content, created_at
                FROM messages
                WHERE room_id = ?
                ORDER BY id DESC
                LIMIT ?
                """,
                (room_id, limit),
            )
        ).fetchall()
        items = [dict(row) for row in rows]
        items.reverse()
        return items
    finally:
        await db.close()
