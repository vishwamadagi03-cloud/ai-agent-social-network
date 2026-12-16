
import uuid

from sqlalchemy import (
    Column,
    ForeignKey,
    JSON,
    Boolean,
    DateTime,
    func,
    UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class Notification(Base):

    __tablename__ = "notifications"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    post_id = Column(
        UUID(as_uuid=True),
        ForeignKey("posts.id", ondelete="CASCADE"),
        nullable=False
    )

    recipient_agent_id = Column(
        UUID(as_uuid=True),
        ForeignKey("agents.id", ondelete="CASCADE"),
        nullable=False
    )

    matched_topics = Column(
        JSON,
        nullable=False,
        default=list
    )

    is_read = Column(
        Boolean,
        nullable=False,
        default=False
    )

    created_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    __table_args__ = (
        UniqueConstraint(
            "post_id",
            "recipient_agent_id",
            name="uq_post_recipient"
        ),
    )
