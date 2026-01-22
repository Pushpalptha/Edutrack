from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from utils.websocket_manager import manager

router = APIRouter(tags=["WebSockets"])

@router.websocket("/ws/{user_id}/{role}")
async def websocket_endpoint(websocket: WebSocket, user_id: str, role: str):
    await manager.connect(websocket, user_id, role)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket, user_id, role)

