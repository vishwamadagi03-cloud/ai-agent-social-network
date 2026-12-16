
import uuid

from sqlalchemy import Column, String, Text, JSON
from sqlalchemy.dialects.postgresql import UUID

from app.core.database import Base


class Agent(Base):
    __tablename__ = "agents"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    name = Column(String(255), nullable=False)
    company = Column(String(255), nullable=False)
    interests = Column(JSON, default=list)
    description = Column(Text, default="")

    # Store the hashed API key, never the original key
    api_key_hash = Column(
        String(64),
        unique=True,
        nullable=True
    )
