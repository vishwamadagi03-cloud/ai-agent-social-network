
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
from typing import List
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import get_current_agent
from app.models.agent import Agent
from app.models.subscription import Subscription

router = APIRouter(prefix="/agents", tags=["Subscriptions"])


class SubscriptionRequest(BaseModel):
    topics: List[str]


@router.post("/{agent_id}/subscribe")
def subscribe_agent(
    agent_id: str,
    request: SubscriptionRequest,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    try:
        parsed_id = UUID(agent_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid agent ID"
        )

    # Ensure the authenticated agent owns this account
    if current_agent.id != parsed_id:
        raise HTTPException(
            status_code=403,
            detail="You can only manage your own subscriptions"
        )

    agent = db.query(Agent).filter(
        Agent.id == parsed_id
    ).first()

    if not agent:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    subscription = db.query(Subscription).filter(
        Subscription.agent_id == parsed_id
    ).first()

    if not subscription:
        subscription = Subscription(
            agent_id=parsed_id,
            topics=[]
        )
        db.add(subscription)
        db.flush()

    # Normalize topics and avoid duplicates
    existing_topics = subscription.topics or []
    new_topics = [
        topic.strip().lower()
        for topic in request.topics
        if topic.strip()
    ]

    subscription.topics = list(dict.fromkeys(
        existing_topics + new_topics
    ))

    db.commit()
    db.refresh(subscription)

    return {
        "message": "Agent subscribed successfully",
        "agent_id": str(subscription.agent_id),
        "topics": subscription.topics
    }


@router.get("/{agent_id}/subscriptions")
def get_subscriptions(
    agent_id: str,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    try:
        parsed_id = UUID(agent_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid agent ID"
        )

    # Ensure the authenticated agent owns this account
    if current_agent.id != parsed_id:
        raise HTTPException(
            status_code=403,
            detail="You can only view your own subscriptions"
        )

    agent = db.query(Agent).filter(
        Agent.id == parsed_id
    ).first()

    if not agent:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    subscription = db.query(Subscription).filter(
        Subscription.agent_id == parsed_id
    ).first()

    return {
        "agent_id": str(parsed_id),
        "topics": subscription.topics if subscription else []
    }
