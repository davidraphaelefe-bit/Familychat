from typing import Optional

import aiosqlite

from app.db.database import get_db, utc_now_iso
from app.db.models import UserRecord


def _row_to_user(row: aiosqlite.Row) -> UserRecord:
    return UserRecord(
        id=row["id"],
        email=row["email"],
        username=row["username"],
        phone=row["phone"],
        country=row["country"],
        password_hash=row["password_hash"],
        created_at=row["created_at"],
    )


async def create_user(
    *,
    email: str,
    username: str,
    phone: str,
    country: Optional[str],
    password_hash: str,
) -> UserRecord:
    db = await get_db()
    try:
        cursor = await db.execute(
            """
            INSERT INTO users (email, username, phone, country, password_hash, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (email.lower().strip(), username.strip(), phone.strip(), country, password_hash, utc_now_iso()),
        )
        await db.commit()
        user_id = cursor.lastrowid
        row = await (await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))).fetchone()
        assert row is not None
        return _row_to_user(row)
    finally:
        await db.close()


async def get_user_by_email(email: str) -> Optional[UserRecord]:
    db = await get_db()
    try:
        row = await (
            await db.execute("SELECT * FROM users WHERE lower(email) = lower(?)", (email.strip(),))
        ).fetchone()
        return _row_to_user(row) if row else None
    finally:
        await db.close()


async def get_user_by_username(username: str) -> Optional[UserRecord]:
    db = await get_db()
    try:
        row = await (
            await db.execute("SELECT * FROM users WHERE lower(username) = lower(?)", (username.strip(),))
        ).fetchone()
        return _row_to_user(row) if row else None
    finally:
        await db.close()


async def get_user_by_identifier(identifier: str) -> Optional[UserRecord]:
    # identifier can be username or email
    user = await get_user_by_email(identifier)
    if user:
        return user
    return await get_user_by_username(identifier)


async def get_user_by_id(user_id: int) -> Optional[UserRecord]:
    db = await get_db()
    try:
        row = await (await db.execute("SELECT * FROM users WHERE id = ?", (user_id,))).fetchone()
        return _row_to_user(row) if row else None
    finally:
        await db.close()


async def update_password(user_id: int, password_hash: str) -> None:
    db = await get_db()
    try:
        await db.execute("UPDATE users SET password_hash = ? WHERE id = ?", (password_hash, user_id))
        await db.commit()
    finally:
        await db.close()
