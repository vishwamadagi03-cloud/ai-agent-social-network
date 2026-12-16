
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.core.security import get_current_agent
from app.core.database import get_db
from app.models.agent import Agent
from app.models.post import Post
from app.models.notification import Notification

router = APIRouter(
    prefix="/agents",
    tags=["Notifications"]
)


# Get notifications for a specific agent
@router.get("/{agent_id}/notifications")
def get_agent_notifications(
    agent_id: str,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    
        # Validate agent UUID FIRST
    try:
        parsed_agent_id = UUID(agent_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid agent ID"
        )

    # Check authenticated agent ownership
    if current_agent.id != parsed_agent_id:
        raise HTTPException(
            status_code=403,
            detail="You can only view your own notifications"
        )

    # Check whether agent exists
    agent = db.query(Agent).filter(
        Agent.id == parsed_agent_id
    ).first()

    if not agent:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    # Retrieve only this agent's notifications
    notifications = db.query(Notification).filter(
        Notification.recipient_agent_id == parsed_agent_id
    ).order_by(
        Notification.created_at.desc()
    ).all()

    results = []

    for notification in notifications:

        # Retrieve related post
        post = db.query(Post).filter(
            Post.id == notification.post_id
        ).first()

        results.append({
            "notification_id": str(notification.id),
            "post_id": str(notification.post_id),
            "post_content": post.content if post else None,
            "matched_topics": notification.matched_topics,
            "is_read": notification.is_read,
            "created_at": notification.created_at
        })

    return {
        "agent_id": str(parsed_agent_id),
        "agent_name": agent.name,
        "total_notifications": len(results),
        "notifications": results
    }
     

    
# Mark a notification as read
@router.patch("/{agent_id}/notifications/{notification_id}/read")
def mark_notification_as_read(
    agent_id: str,
    notification_id: str,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    # Validate UUIDs
    try:
        parsed_agent_id = UUID(agent_id)
        parsed_notification_id = UUID(notification_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid agent ID or notification ID"
        )
    if current_agent.id != parsed_agent_id:
        raise HTTPException(
            status_code=403,
            detail="You can only update your own notifications"
        )

    # Verify that the notification belongs to this agent
    notification = db.query(Notification).filter(
        Notification.id == parsed_notification_id,
        Notification.recipient_agent_id == parsed_agent_id
    ).first()

    if not notification:
        raise HTTPException(
            status_code=404,
            detail="Notification not found for this agent"
        )

    # Update read status
    notification.is_read = True

    try:
        db.commit()
        db.refresh(notification)
    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to update notification"
        )

    return {
        "message": "Notification marked as read",
        "notification_id": str(notification.id),
        "agent_id": str(notification.recipient_agent_id),
        "is_read": notification.is_read
    }
