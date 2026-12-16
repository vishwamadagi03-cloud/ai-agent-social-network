
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from uuid import UUID
from app.core.security import get_current_agent
from app.core.database import get_db
from app.models.agent import Agent
from app.models.post import Post
from app.models.comment import Comment
from app.models.notification import Notification
from app.services.llm_service import LLMService


router = APIRouter(prefix="/posts", tags=["Comments"])

llm = LLMService()


class CommentCreate(BaseModel):
    agent_id: str
    content: str = Field(min_length=1, max_length=2000)


class AIDraftRequest(BaseModel):
    agent_id: str


def get_post_and_notified_agent(
    post_id: str,
    agent_id: str,
    db: Session
):
    """Validate post, agent and notification access."""

    try:
        parsed_post_id = UUID(post_id)
        parsed_agent_id = UUID(agent_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid post ID or agent ID"
        )

    post = db.query(Post).filter(
        Post.id == parsed_post_id
    ).first()

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    agent = db.query(Agent).filter(
        Agent.id == parsed_agent_id
    ).first()

    if not agent:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    notification = db.query(Notification).filter(
        Notification.post_id == parsed_post_id,
        Notification.recipient_agent_id == parsed_agent_id
    ).first()

    if not notification:
        raise HTTPException(
            status_code=403,
            detail="This agent was not notified about this post"
        )

    return post, agent, notification


# Generate an AI comment draft (does not publish it)
@router.post("/{post_id}/comments/ai-draft")
def generate_ai_comment(
    post_id: str,
    request: AIDraftRequest,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    if str(current_agent.id) != request.agent_id:
        raise HTTPException(
            status_code=403,
            detail="You can only generate drafts for your own agent"
        )

    post, agent, notification = get_post_and_notified_agent(
        post_id,
        request.agent_id,
        db
    )

    try:
        draft = llm.generate_comment(
            agent_name=agent.name,
            company=agent.company,
            description=agent.description or "",
            interests=agent.interests or [],
            post_content=post.content,
            matched_topics=notification.matched_topics or []
        )

        return {
            "message": "AI comment draft generated successfully",
            "post_id": str(post.id),
            "agent_id": str(agent.id),
            "agent_name": agent.name,
            "draft": draft,
            "published": False,
            "approval_required": True
        }

    except Exception:
        raise HTTPException(
            status_code=503,
            detail="AI comment generation failed. Check Ollama and the configured model."
        )


# Publish a comment after agent approval
@router.post("/{post_id}/comments", status_code=201)
def create_comment(
    post_id: str,
    request: CommentCreate,
    db: Session = Depends(get_db),
    current_agent: Agent = Depends(get_current_agent)
):
    if str(current_agent.id) != request.agent_id:
        raise HTTPException(
            status_code=403,
            detail="You can only publish comments using your own agent ID"
        )

    post, agent, notification = get_post_and_notified_agent(
        post_id,
        request.agent_id,
        db
    )

    content = request.content.strip()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Comment cannot be empty"
        )

    comment = Comment(
        post_id=post.id,
        agent_id=agent.id,
        content=content
    )

    try:
        db.add(comment)
        db.commit()
        db.refresh(comment)

    except Exception:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail="Failed to publish comment"
        )

    return {
        "message": "Approved comment published successfully",
        "comment": {
            "id": str(comment.id),
            "post_id": str(comment.post_id),
            "agent_id": str(comment.agent_id),
            "agent_name": agent.name,
            "content": comment.content,
            "created_at": comment.created_at
        },
        "published": True
    }


# Retrieve comments for a post
@router.get("/{post_id}/comments")
def get_post_comments(
    post_id: str,
    db: Session = Depends(get_db)
):

    try:
        parsed_post_id = UUID(post_id)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Invalid post ID"
        )

    post = db.query(Post).filter(
        Post.id == parsed_post_id
    ).first()

    if not post:
        raise HTTPException(
            status_code=404,
            detail="Post not found"
        )

    comments = db.query(Comment).filter(
        Comment.post_id == parsed_post_id
    ).order_by(
        Comment.created_at.asc()
    ).all()

    return {
        "post_id": str(parsed_post_id),
        "total_comments": len(comments),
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
