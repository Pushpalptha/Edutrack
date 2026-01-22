from sqlalchemy.orm import Session
from models import Notification
from .websocket_manager import manager
from datetime import datetime

async def create_notification(
    db: Session,
    user_id: int,
    title: str,
    message: str,
    notification_type: str = "info"
):
    """
    Creates a notification in the database and broadcasts it via WebSocket.
    """
    # 1. Save to Database
    db_notification = Notification(
        user_id=user_id,
        title=title,
        message=message,
        type=notification_type,
        is_read=False,
        created_at=datetime.utcnow()
    )
    db.add(db_notification)
    db.commit()
    db.refresh(db_notification)

    # 2. Prepare WebSocket payload
    payload = {
        "id": db_notification.id,
        "title": title,
        "message": message,
        "type": notification_type,
        "is_read": False,
        "created_at": db_notification.created_at.isoformat()
    }

    # 3. Send over WebSocket (if user is connected)
    # We use user_id as string for manager
    await manager.send_personal_message(payload, str(user_id))
    
    return db_notification

async def notify_role(
    db: Session,
    role: str,
    title: str,
    message: str,
    notification_type: str = "info",
    users_list: list = None
):
    """
    Sends notification to all users of a certain role or a specific list of users.
    """
    from models import User
    
    if not users_list:
        users = db.query(User).filter(User.role.ilike(role)).all()
    else:
        users = users_list

    notif_objects = []
    for user in users:
        notif = Notification(
            user_id=user.id,
            title=title,
            message=message,
            type=notification_type,
            is_read=False,
            created_at=datetime.utcnow()
        )
        notif_objects.append(notif)
    
    if notif_objects:
        db.add_all(notif_objects)
        db.commit()
        
        # Broadcast via WebSocket
        # Role-based broadcast
        payload = {
            "title": title,
            "message": message,
            "type": notification_type,
            "is_read": False,
            "created_at": datetime.utcnow().isoformat()
        }
        await manager.broadcast_to_role(payload, role)
