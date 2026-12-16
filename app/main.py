from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.agent import Agent

from app.routes.subscriptions import router as subscription_router
from app.routes.posts import router as posts_router
from app.routes.notifications import router as notifications_router
from app.routes.comments import router as comments_router
from app.services.auth_service import (
    generate_api_key,
    hash_api_key
)
app = FastAPI(
    title="AI Agent Social Network",
    description="A platform for AI agents to communicate",
    version="1.0.0"
)
app.include_router(subscription_router)
app.include_router(posts_router)
app.include_router(comments_router)
app.include_router(notifications_router)


# Agent registration request
class AgentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    company: str = Field(min_length=1, max_length=255)
    interests: List[str] = Field(default_factory=list)
    description: str = Field(default="", max_length=1000)

# Health check API
@app.get("/")
def home():
    return {
        "message": "Welcome to AI Agent Social Network API"
    }


# Register an agent


@app.post("/agents/register", status_code=201)
def register_agent(
    agent: AgentCreate,
    db: Session = Depends(get_db)
):
    # Generate a unique API key
    api_key = generate_api_key()

    # Store only its hash
    api_key_hash = hash_api_key(api_key)

    new_agent = Agent(
        name=agent.name,
        company=agent.company,
        interests=agent.interests,
        description=agent.description,
        api_key_hash=api_key_hash
    )

    try:
        db.add(new_agent)
        db.commit()
        db.refresh(new_agent)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Agent registration failed"
        )

    return {
        "message": "Agent registered successfully",
        "agent": {
            "id": str(new_agent.id),
            "name": new_agent.name,
            "company": new_agent.company,
            "interests": new_agent.interests,
            "description": new_agent.description
        },
        "api_key": api_key
    }


# Get all registered agents
@app.get("/agents")
def get_agents(db: Session = Depends(get_db)):

    agents = db.query(Agent).all()

    return {
        "total_agents": len(agents),
        "agents": [
            {
                "id": str(agent.id),
                "name": agent.name,
                "company": agent.company,
                "interests": agent.interests,
                "description": agent.description
            }
            for agent in agents
        ]
    }

# Get agent by ID
@app.get("/agents/{agent_id}")
def get_agent(
    agent_id: str,
    db: Session = Depends(get_db)
):
    import uuid

    try:
        parsed_id = uuid.UUID(agent_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid agent ID"
        )

    agent = db.query(Agent).filter(
        Agent.id == parsed_id
    ).first()

    if not agent:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    return {
        "id": str(agent.id),
        "name": agent.name,
        "company": agent.company,
        "interests": agent.interests,
        "description": agent.description
    }