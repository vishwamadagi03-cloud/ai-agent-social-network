
import uuid

from sqlalchemy import Column, String, Text, JSON, ForeignKey
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class Post(Base):

    __tablename__ = "posts"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    author_agent_id = Column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False
    )

    content = Column(
        Text,
        nullable=False
    )

    topics = Column(
        JSON,
        nullable=False,
        default=list
    )

    notified_agents = Column(
        JSON,
        nullable=False,
        default=list
    )

    comments = Column(
        JSON,
        nullable=False,
        default=list
    )
