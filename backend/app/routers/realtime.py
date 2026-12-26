import json
from typing import Dict, List

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from app.core.config import get_settings
from app.core.security import decode_access_token
from app.db.storage import get_user_by_id, list_recent_messages, save_message
from app.schemas.chat import ChatMessageIn

router = APIRouter(tags=["realtime"])


class ConnectionManager:
    def __init__(self) -> None:
        self.rooms: Dict[str, List[WebSocket]] = {}

    async def connect(self, room_id: str, websocket: WebSocket) -> None:
        await websocket.accept()
        self.rooms.setdefault(room_id, []).append(websocket)

    def disconnect(self, room_id: str, websocket: WebSocket) -> None:
        connections = self.rooms.get(room_id, [])
        if websocket in connections:
            connections.remove(websocket)
        if not connections and room_id in self.rooms:
            del self.rooms[room_id]

    async def broadcast(self, room_id: str, payload: dict) -> None:
        for ws in list(self.rooms.get(room_id, [])):
            try:
                await ws.send_json(payload)
            except Exception:
                # Drop dead connections; they'll be cleaned up on disconnect.
                self.disconnect(room_id, ws)


manager = ConnectionManager()


@router.websocket("/api/ws")
async def websocket_endpoint(websocket: WebSocket) -> None:
    settings = get_settings()
    token = websocket.cookies.get(settings.cookie_name)
    payload = decode_access_token(token) if token else None
    if not payload or "sub" not in payload:
        await websocket.close(code=4401)  # unauthorized
        return

    try:
        user_id = int(payload["sub"])
    except (TypeError, ValueError):
        await websocket.close(code=4401)
        return

    user = await get_user_by_id(user_id)
    if not user:
        await websocket.close(code=4401)
        return

    room_id = websocket.query_params.get("room", "family")
    await manager.connect(room_id, websocket)

    # Send recent history and presence event
    history = await list_recent_messages(room_id, limit=50)
    await websocket.send_json({"type": "history", "room_id": room_id, "messages": history})
    await manager.broadcast(
        room_id,
        {"type": "presence", "room_id": room_id, "user_id": user.id, "username": user.username, "status": "online"},
    )

    try:
        while True:
            raw = await websocket.receive_text()
            try:
                data = json.loads(raw)
                msg = ChatMessageIn.model_validate(data)
            except (json.JSONDecodeError, ValidationError):
                await websocket.send_json({"type": "error", "message": "Invalid message format"})
                continue

            if msg.type == "typing":
                await manager.broadcast(
                    room_id,
                    {
                        "type": "typing",
                        "room_id": room_id,
                        "user_id": user.id,
                        "username": user.username,
                    },
                )
                continue

            content = (msg.content or "").strip()
            if not content:
                continue

            saved = await save_message(room_id=room_id, user_id=user.id, username=user.username, content=content)
            await manager.broadcast(
                room_id,
                {
                    "type": "message",
                    "room_id": saved["room_id"],
                    "user_id": saved["user_id"],
                    "username": saved["username"],
                    "content": saved["content"],
                    "created_at": saved["created_at"],
                    "id": saved["id"],
                },
            )
    except WebSocketDisconnect:
        manager.disconnect(room_id, websocket)
        await manager.broadcast(
            room_id,
            {"type": "presence", "room_id": room_id, "user_id": user.id, "username": user.username, "status": "offline"},
        )
