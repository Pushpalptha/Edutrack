from typing import List, Dict
from fastapi import WebSocket

class ConnectionManager:
    def __init__(self):
        # Map of user_id to List of WebSockets (a user might have multiple tabs)
        self.user_connections: Dict[str, List[WebSocket]] = {}
        # Map of role to List of WebSockets
        self.role_connections: Dict[str, List[WebSocket]] = {
            "admin": [],
            "teacher": [],
            "student": [],
            "parent": []
        }

    async def connect(self, websocket: WebSocket, user_id: str = None, role: str = None):
        await websocket.accept()
        
        if user_id:
            if user_id not in self.user_connections:
                self.user_connections[user_id] = []
            self.user_connections[user_id].append(websocket)
            
        if role and role.lower() in self.role_connections:
            role_key = role.lower()
            if role_key not in self.role_connections:
                self.role_connections[role_key] = []
            self.role_connections[role_key].append(websocket)

    def disconnect(self, websocket: WebSocket, user_id: str = None, role: str = None):
        if user_id and user_id in self.user_connections:
            if websocket in self.user_connections[user_id]:
                self.user_connections[user_id].remove(websocket)
                if not self.user_connections[user_id]:
                    del self.user_connections[user_id]
        
        if role and role.lower() in self.role_connections:
            role_key = role.lower()
            if websocket in self.role_connections.get(role_key, []):
                self.role_connections[role_key].remove(websocket)

    async def send_personal_message(self, message: dict, user_id: str):
        if user_id in self.user_connections:
            for connection in self.user_connections[user_id]:
                try:
                    await connection.send_json(message)
                except:
                    pass

    async def broadcast_to_role(self, message: dict, role: str):
        role_key = role.lower()
        if role_key in self.role_connections:
            for connection in self.role_connections[role_key]:
                try:
                    await connection.send_json(message)
                except:
                    pass

    async def broadcast(self, message: dict):
        for user_list in self.user_connections.values():
            for connection in user_list:
                try:
                    await connection.send_json(message)
                except:
                    pass

manager = ConnectionManager()
