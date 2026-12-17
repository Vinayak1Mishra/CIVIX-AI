import asyncio
import logging
from collections import defaultdict
from typing import Dict, Optional, Set

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

logger = logging.getLogger(__name__)
websocket_router = APIRouter()


class ConnectionManager:
    def __init__(self):
        self.active_connections: Dict[str, Set[WebSocket]] = defaultdict(set)
        self.loop: Optional[asyncio.AbstractEventLoop] = None  # set when the app starts

    def connect(self, websocket: WebSocket, user_id: str):
        self.active_connections[user_id].add(websocket)

    def disconnect(self, websocket: WebSocket, user_id: str):
        self.active_connections[user_id].discard(websocket)
        if not self.active_connections[user_id]:
            self.active_connections.pop(user_id, None)

    async def send_to_user(self, user_id: str, message: dict):
        for ws in list(self.active_connections.get(user_id, ())):
            try:
                await ws.send_json(message)
            except Exception:
                self.disconnect(ws, user_id)

    def push(self, user_id: str, message: dict):
        """Safe to call from any thread."""
        if self.loop and self.loop.is_running() and user_id in self.active_connections:
            asyncio.run_coroutine_threadsafe(self.send_to_user(user_id, message), self.loop)


manager = ConnectionManager()


def _user_id_for(token: str) -> Optional[str]:
    from app.authentication.auth import user_from_token
    from app.database.connection import SessionLocal
    with SessionLocal() as db:
        user = user_from_token(token, db)
        return str(user.id) if user else None


@websocket_router.websocket("/notifications")
async def websocket_notifications(websocket: WebSocket):
    """
    Live notifications. The first message must be {"token": "<login token>"}; it is sent as a
    message rather than in the address, so it never ends up in server logs.
    """
    await websocket.accept()
    user_id = None
    try:
        hello = await asyncio.wait_for(websocket.receive_json(), timeout=10)
        token = hello.get("token") if isinstance(hello, dict) else None
        user_id = await asyncio.to_thread(_user_id_for, token) if token else None
        if not user_id:
            await websocket.close(code=4401, reason="Please sign in")
            return
        manager.connect(websocket, user_id)
        await websocket.send_json({"type": "ready"})
        while True:
            if await websocket.receive_text() == "ping":
                await websocket.send_json({"type": "pong"})
    except (WebSocketDisconnect, asyncio.TimeoutError, ValueError, RuntimeError):
        pass
    finally:
        if user_id:
            manager.disconnect(websocket, user_id)
