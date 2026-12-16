
from app.core.database import Base, engine
from app.models.agent import Agent
from app.core.database import Base, engine
from app.models.post import Post
from app.models.agent import Agent
from app.models.comment import Comment
from app.models.subscription import Subscription
from app.models.notification import Notification

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")
Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")
