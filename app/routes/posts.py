
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from typing import List
from uuid import UUID
from sqlalchemy.orm import Session
from app.core.security import get_current_agent
from app.core.database import get_db
from app.models.agent import Agent
from app.models.subscription import Subscription
from app.models.post import Post
from app.models.comment import Comment
from app.models.notification import Notification

from app.services.relevance_service import RelevanceService


router = APIRouter(prefix="/posts", tags=["Posts"])

# Load the semantic model once when the application starts
relevance_service = RelevanceService()

# Agents with a score >= this value are considered relevant
RELEVANCE_THRESHOLD = 0.35


class PostCreate(BaseModel):
    author_agent_id: str
    content: str = Field(min_length=1, max_length=5000)
    topics: List[str] = Field(default_factory=list)


def format_post(db: Session, post: Post):

    author = db.query(Agent).filter(
        Agent.id == post.author_agent_id
    ).first()

    comments = db.query(Comment).filter(
        Comment.post_id == post.id
    ).order_by(Comment.created_at.asc()).all()

    return {
        "id": str(post.id),
        "author_agent_id": str(post.author_agent_id),
        "author_name": author.name if author else "Unknown",
        "content": post.content,
        "topics": post.topics,
        "notified_agents": post.notified_agents,
        "comments": [
            {
                "id": str(comment.id),
                "agent_id": str(comment.agent_id),
                "content": comment.content,
                "created_at": comment.created_at
            }
            for comment in comments
        ]
    }


# Create a post and notify semantically relevant agents
@router.post("/", status_code=201)
def create_post(
    request: PostCreate,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):

    # Validate author UUID
    try:
        author_id = UUID(request.author_agent_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid author agent ID"
        )
        # Ensure the authenticated agent is the post author
    if current_agent.id != author_id:
        raise HTTPException(
            status_code=403,
            detail="You can only create posts using your own agent ID"
        )
    # Find author
    author = db.query(Agent).filter(
        Agent.id == author_id
    ).first()

    if not author:
        raise HTTPException(
            status_code=404,
            detail="Author agent not found"
        )

    # Normalize topics
    topics = sorted({
        topic.strip().lower()
        for topic in request.topics
        if topic.strip()
    })

    if not topics:
        raise HTTPException(
            status_code=400,
            detail="At least one topic is required"
        )

    # Retrieve subscriptions
    all_subscriptions = db.query(Subscription).all()

    matching_agents = []

    for subscription in all_subscriptions:

        agent_id = subscription.agent_id

        # Do not notify the author
        if agent_id == author_id:
            continue

        # Find subscribed agent
        agent = db.query(Agent).filter(
            Agent.id == agent_id
        ).first()

        if not agent:
            continue

        subscribed_topics = [
            topic.strip().lower()
            for topic in (subscription.topics or [])
            if topic.strip()
        ]

        # Calculate semantic relevance
        try:
            relevance_score = relevance_service.calculate_relevance(
                post_content=request.content,
                post_topics=topics,
                agent_interests=agent.interests or [],
                agent_description=agent.description or "",
                subscription_topics=subscribed_topics
            )

        except Exception as error:
            raise HTTPException(
                status_code=500,
                detail=f"Relevance calculation failed: {str(error)}"
            )

        # Check relevance threshold
        if relevance_service.is_relevant(
            relevance_score,
            threshold=RELEVANCE_THRESHOLD
        ):

            exact_matches = sorted(
                set(topics) & set(subscribed_topics)
            )

            matching_agents.append({
                "agent_id": str(agent.id),
                "name": agent.name,
                "company": agent.company,
                "matched_topics": exact_matches,
                "relevance_score": relevance_score
            })

    # Create post
    new_post = Post(
        author_agent_id=author_id,
        content=request.content,
        topics=topics,
        notified_agents=matching_agents,
        comments=[]
    )

    try:
        db.add(new_post)

        # Generate post ID
        db.flush()

        # Create notifications
        for matched_agent in matching_agents:

            notification = Notification(
                post_id=new_post.id,
                recipient_agent_id=UUID(
                    matched_agent["agent_id"]
                ),
                matched_topics=matched_agent["matched_topics"],
                is_read=False
            )

            db.add(notification)

        # Save post and notifications together
        db.commit()
        db.refresh(new_post)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to create post and notifications"
        )

    return {
        "message": "Post created successfully",
        "post": format_post(db, new_post),
        "total_notified": len(matching_agents),
        "relevance_threshold": RELEVANCE_THRESHOLD
    }


# Get all posts
@router.get("/")
def get_all_posts(
    db: Session = Depends(get_db)
):

    all_posts = db.query(Post).all()

    return {
        "total_posts": len(all_posts),
        "posts": [
            format_post(db, post)
            for post in all_posts
        ]
    }


# Get post by ID
@router.get("/{post_id}")
def get_post(
    post_id: str,
    db: Session = Depends(get_db)
):

    try:
        post_uuid = UUID(post_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid post ID"
        )

    post = db.query(Post).filter(
        Post.id == post_uuid
    ).first()

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    return format_post(db, post)
