from typing import Optional

from fastapi import Cookie, Depends, HTTPException, status

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.db.models import UserRecord
from app.db.storage import get_user_by_id


async def get_current_user(
    access_token: Optional[str] = Cookie(default=None, alias=get_settings().cookie_name),
) -> UserRecord:
    # Note: Cookie alias is evaluated at import time using settings; works for our simple setup.
    if not access_token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    payload = decode_access_token(access_token)
    if not payload or "sub" not in payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session")

    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid session")

    user = await get_user_by_id(user_id)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


async def get_optional_user(
    access_token: Optional[str] = Cookie(default=None, alias=get_settings().cookie_name),
) -> Optional[UserRecord]:
    if not access_token:
        return None
    payload = decode_access_token(access_token)
    if not payload or "sub" not in payload:
        return None
    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError):
        return None
    return await get_user_by_id(user_id)
