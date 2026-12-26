"""Storage facade: Astra DB when configured, otherwise local SQLite."""

from typing import Any, Dict, List, Optional

from app.core.config import get_settings
from app.db import astra
from app.db import database as sqlite_db
from app.db import messages as sqlite_messages
from app.db import users as sqlite_users
from app.db.models import UserRecord


def backend_name() -> str:
    return "astra" if get_settings().astra_enabled else "sqlite"


async def init_db() -> None:
    if get_settings().astra_enabled:
        await astra.init_db()
    else:
        await sqlite_db.init_db()


async def create_user(
    *,
    email: str,
    username: str,
    phone: str,
    country: Optional[str],
    password_hash: str,
) -> UserRecord:
    if get_settings().astra_enabled:
        return await astra.create_user(
            email=email, username=username, phone=phone,
            country=country, password_hash=password_hash,
        )
    return await sqlite_users.create_user(
        email=email, username=username, phone=phone,
        country=country, password_hash=password_hash,
    )


async def get_user_by_email(email: str) -> Optional[UserRecord]:
    if get_settings().astra_enabled:
        return await astra.get_user_by_email(email)
    return await sqlite_users.get_user_by_email(email)


async def get_user_by_username(username: str) -> Optional[UserRecord]:
    if get_settings().astra_enabled:
        return await astra.get_user_by_username(username)
    return await sqlite_users.get_user_by_username(username)


async def get_user_by_identifier(identifier: str) -> Optional[UserRecord]:
    if get_settings().astra_enabled:
        return await astra.get_user_by_identifier(identifier)
    return await sqlite_users.get_user_by_identifier(identifier)


async def get_user_by_id(user_id: int) -> Optional[UserRecord]:
    if get_settings().astra_enabled:
        return await astra.get_user_by_id(user_id)
    return await sqlite_users.get_user_by_id(user_id)


async def update_password(user_id: int, password_hash: str) -> None:
    if get_settings().astra_enabled:
        await astra.update_password(user_id, password_hash)
    else:
        await sqlite_users.update_password(user_id, password_hash)


async def save_message(*, room_id: str, user_id: int, username: str, content: str) -> Dict[str, Any]:
    if get_settings().astra_enabled:
        return await astra.save_message(
            room_id=room_id, user_id=user_id, username=username, content=content
        )
    return await sqlite_messages.save_message(
        room_id=room_id, user_id=user_id, username=username, content=content
    )


async def list_recent_messages(room_id: str, limit: int = 50) -> List[Dict[str, Any]]:
    if get_settings().astra_enabled:
        return await astra.list_recent_messages(room_id, limit=limit)
    return await sqlite_messages.list_recent_messages(room_id, limit=limit)
