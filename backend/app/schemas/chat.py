from typing import Literal, Optional

from pydantic import BaseModel, Field


class ChatMessageIn(BaseModel):
    type: Literal["message", "typing"] = "message"
    room_id: str = Field(default="family", min_length=1, max_length=64)
    content: Optional[str] = Field(default=None, max_length=2000)


class ChatMessageOut(BaseModel):
    type: str
    room_id: str
    user_id: Optional[int] = None
    username: Optional[str] = None
    content: Optional[str] = None
    created_at: Optional[str] = None
