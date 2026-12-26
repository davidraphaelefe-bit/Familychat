"""Astra DB (DataStax Data API) storage for users and chat messages.

Uses the ASTRAL_DATABASE_URL / ASTRAL_DATABASE_TOKEN credentials from .env.
Existing SQLite data is copied into Astra on first startup without deleting anything.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

from astrapy import DataAPIClient
from astrapy.constants import ReturnDocument

from app.core.config import get_settings
from app.db.database import utc_now_iso
from app.db.models import UserRecord

_client: Optional[DataAPIClient] = None
_database = None
_collections: Dict[str, Any] = {}


def _get_database():
    global _client, _database
    settings = get_settings()
    if _database is None:
        _client = DataAPIClient(settings.astral_database_token)
        _database = _client.get_async_database(
            api_endpoint=settings.astral_database_url,
            keyspace=settings.astra_keyspace,
        )
    return _database


def _collection(name: str):
    if name not in _collections:
        _collections[name] = _get_database().get_collection(name)
    return _collections[name]


def _doc_to_user(doc: Dict[str, Any]) -> UserRecord:
    return UserRecord(
        id=int(doc["id"]),
        email=doc["email"],
        username=doc["username"],
        phone=doc["phone"],
        country=doc.get("country"),
        password_hash=doc["password_hash"],
        created_at=doc["created_at"],
    )


def _doc_to_message(doc: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "id": int(doc["id"]),
        "room_id": doc["room_id"],
        "user_id": int(doc["user_id"]),
        "username": doc["username"],
        "content": doc["content"],
        "created_at": doc["created_at"],
    }


async def _next_id(counter_key: str) -> int:
    doc = await _collection("counters").find_one_and_update(
        {"_id": counter_key},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    assert doc is not None
    return int(doc["seq"])


async def _seed_from_sqlite() -> None:
    """One-time, non-destructive copy of existing local SQLite data into Astra."""
    import sqlite3

    db_path = Path(__file__).resolve().parents[2] / "app.db"
    if not db_path.exists():
        return

    con = sqlite3.connect(db_path)
    con.row_factory = sqlite3.Row
    try:
        try:
            user_rows = con.execute("SELECT * FROM users ORDER BY id").fetchall()
        except sqlite3.Error:
            user_rows = []

        users_col = _collection("users")
        if user_rows and await users_col.find_one({}) is None:
            docs = [
                {
                    "_id": str(row["id"]),
                    "id": int(row["id"]),
                    "email": row["email"],
                    "email_lower": row["email"].lower().strip(),
                    "username": row["username"],
                    "username_lower": row["username"].lower().strip(),
                    "phone": row["phone"],
                    "country": row["country"],
                    "password_hash": row["password_hash"],
                    "created_at": row["created_at"],
                }
                for row in user_rows
            ]
            await users_col.insert_many(docs)
            await _collection("counters").update_one(
                {"_id": "user_id"},
                {"$max": {"seq": max(d["id"] for d in docs)}},
                upsert=True,
            )

        try:
            message_rows = con.execute("SELECT * FROM messages ORDER BY id").fetchall()
        except sqlite3.Error:
            message_rows = []

        messages_col = _collection("messages")
        if message_rows and await messages_col.find_one({}) is None:
            docs = [
                {
                    "_id": str(row["id"]),
                    "id": int(row["id"]),
                    "room_id": row["room_id"],
                    "user_id": int(row["user_id"]),
                    "username": row["username"],
                    "content": row["content"],
                    "created_at": row["created_at"],
                }
                for row in message_rows
            ]
            await messages_col.insert_many(docs)
            await _collection("counters").update_one(
                {"_id": "message_id"},
                {"$max": {"seq": max(d["id"] for d in docs)}},
                upsert=True,
            )
    finally:
        con.close()


async def init_db() -> None:
    db = _get_database()
    existing = set(await db.list_collection_names())
    for name in ("users", "messages", "counters"):
        if name not in existing:
            await db.create_collection(name)
    _collections.clear()
    await _seed_from_sqlite()


async def create_user(
    *,
    email: str,
    username: str,
    phone: str,
    country: Optional[str],
    password_hash: str,
) -> UserRecord:
    clean_email = email.lower().strip()
    clean_username = username.strip()
    user_id = await _next_id("user_id")
    doc = {
        "_id": str(user_id),
        "id": user_id,
        "email": clean_email,
        "email_lower": clean_email,
        "username": clean_username,
        "username_lower": clean_username.lower(),
        "phone": phone.strip(),
        "country": country,
        "password_hash": password_hash,
        "created_at": utc_now_iso(),
    }
    await _collection("users").insert_one(doc)
    return _doc_to_user(doc)


async def get_user_by_email(email: str) -> Optional[UserRecord]:
    doc = await _collection("users").find_one({"email_lower": email.strip().lower()})
    return _doc_to_user(doc) if doc else None


async def get_user_by_username(username: str) -> Optional[UserRecord]:
    doc = await _collection("users").find_one({"username_lower": username.strip().lower()})
    return _doc_to_user(doc) if doc else None


async def get_user_by_identifier(identifier: str) -> Optional[UserRecord]:
    user = await get_user_by_email(identifier)
    if user:
        return user
    return await get_user_by_username(identifier)


async def get_user_by_id(user_id: int) -> Optional[UserRecord]:
    doc = await _collection("users").find_one({"_id": str(user_id)})
    return _doc_to_user(doc) if doc else None


async def update_password(user_id: int, password_hash: str) -> None:
    await _collection("users").update_one(
        {"_id": str(user_id)},
        {"$set": {"password_hash": password_hash}},
    )


async def save_message(*, room_id: str, user_id: int, username: str, content: str) -> Dict[str, Any]:
    message_id = await _next_id("message_id")
    doc = {
        "_id": str(message_id),
        "id": message_id,
        "room_id": room_id,
        "user_id": user_id,
        "username": username,
        "content": content,
        "created_at": utc_now_iso(),
    }
    await _collection("messages").insert_one(doc)
    return _doc_to_message(doc)


async def list_recent_messages(room_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    cursor = _collection("messages").find(
        {"room_id": room_id},
        sort={"id": -1},
        limit=limit,
    )
    items = [_doc_to_message(doc) async for doc in cursor]
    items.reverse()
    return items
