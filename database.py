from sqlalchemy import create_engine, Column, Integer, String, DateTime, Text, Float, Boolean, ForeignKey, Index
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship, joinedload
from sqlalchemy.sql import func
from datetime import datetime, timezone, timedelta
from typing import Optional, List
import logging

from config import Config

# Configure logging
logging.basicConfig(level=getattr(logging, Config.LOG_LEVEL))
logger = logging.getLogger(__name__)

# Database setup
engine = create_engine(Config.DATABASE_URL, echo=False)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class Channel(Base):
    __tablename__ = "channels"
    
    id = Column(Integer, primary_key=True, index=True)
    channel_id = Column(Integer, unique=True, index=True)
    username = Column(String, unique=True, index=True)
    title = Column(String)
    description = Column(Text, nullable=True)
    subscribers_count = Column(Integer, default=0)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())
    
    # Relationships
    posts = relationship("Post", back_populates="channel")
    stats = relationship("ChannelStats", back_populates="channel")

class Post(Base):
    __tablename__ = "posts"
    
    id = Column(Integer, primary_key=True, index=True)
    message_id = Column(Integer, index=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), index=True)
    text = Column(Text, nullable=True)
    date = Column(DateTime, index=True)
    views = Column(Integer, default=0)
    forwards = Column(Integer, default=0)
    replies = Column(Integer, default=0)
    reactions_count = Column(Integer, default=0)
    reactions_data = Column(Text, nullable=True)  # JSON string
    media_type = Column(String, nullable=True)
    media_url = Column(String, nullable=True)
    links = Column(Text, nullable=True)  # JSON string
    engagement_rate = Column(Float, default=0.0)
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    channel = relationship("Channel", back_populates="posts")

class ChannelStats(Base):
    __tablename__ = "channel_stats"
    
    id = Column(Integer, primary_key=True, index=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), index=True)
    date = Column(DateTime, index=True)
    avg_views = Column(Float, default=0.0)
    avg_engagement_rate = Column(Float, default=0.0)
    total_posts = Column(Integer, default=0)
    total_reactions = Column(Integer, default=0)
    total_forwards = Column(Integer, default=0)
    total_replies = Column(Integer, default=0)
    created_at = Column(DateTime, default=func.now())
    
    # Relationships
    channel = relationship("Channel", back_populates="stats")

class UserSubscription(Base):
    __tablename__ = "user_subscriptions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True)
    channel_id = Column(Integer, ForeignKey("channels.id"), index=True)
    is_active = Column(Boolean, default=True)
    report_frequency = Column(String, default="weekly")  # daily, weekly, monthly
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

# Create indexes for better performance
Index('idx_posts_channel_date', Post.channel_id, Post.date)
Index('idx_stats_channel_date', ChannelStats.channel_id, ChannelStats.date)

class DatabaseManager:
    def __init__(self):
        self.engine = engine
        self.SessionLocal = SessionLocal
    
    def create_tables(self):
        """Create all tables"""
        try:
            Base.metadata.create_all(bind=self.engine)
            logger.info("Database tables created successfully")
        except Exception as e:
            logger.error(f"Error creating tables: {e}")
            raise
    
    def get_session(self):
        """Get database session"""
        return self.SessionLocal()
    
    def add_channel(self, channel_id: int, username: str, title: str, description: str = None) -> Channel:
        """Add or update channel"""
        with self.get_session() as session:
            channel = session.query(Channel).filter(Channel.channel_id == channel_id).first()
            if channel:
                channel.username = username
                channel.title = title
                channel.description = description
                channel.updated_at = datetime.now()
            else:
                channel = Channel(
                    channel_id=channel_id,
                    username=username,
                    title=title,
                    description=description
                )
                session.add(channel)
            
            session.commit()
            session.refresh(channel)
            return channel
    
    def add_post(self, message_id: int, channel_id: int, text: str, date: datetime, 
                 views: int = 0, forwards: int = 0, replies: int = 0, 
                 reactions_count: int = 0, reactions_data: str = None,
                 media_type: str = None, media_url: str = None, links: str = None) -> Post:
        """Add post if it doesn't exist"""
        with self.get_session() as session:
            # Check if post already exists
            existing_post = session.query(Post).filter(
                Post.message_id == message_id,
                Post.channel_id == channel_id
            ).first()
            
            if existing_post:
                # Update existing post
                existing_post.views = views
                existing_post.forwards = forwards
                existing_post.replies = replies
                existing_post.reactions_count = reactions_count
                existing_post.reactions_data = reactions_data
                existing_post.media_type = media_type
                existing_post.media_url = media_url
                existing_post.links = links
                post = existing_post
            else:
                # Create new post
                post = Post(
                    message_id=message_id,
                    channel_id=channel_id,
                    text=text,
                    date=date,
                    views=views,
                    forwards=forwards,
                    replies=replies,
                    reactions_count=reactions_count,
                    reactions_data=reactions_data,
                    media_type=media_type,
                    media_url=media_url,
                    links=links
                )
                session.add(post)
            
            session.commit()
            session.refresh(post)
            return post
    
    def get_channel_posts(self, channel_id: int, limit: int = 100, days_back: int = 30) -> List[Post]:
        """Get posts for channel with optional filtering"""
        with self.get_session() as session:
            query = session.query(Post).filter(Post.channel_id == channel_id)
            
            if days_back:
                # Используем aware-aware сравнение
                cutoff_date = datetime.now(timezone.utc) - timedelta(days=days_back)
                query = query.filter(Post.date >= cutoff_date)
            
            return query.order_by(Post.date.desc()).limit(limit).all()
    
    # -------------------------------------------------------------
    # ИЗМЕНЁННЫЙ МЕТОД: Используем жадную загрузку (eager loading)
    # -------------------------------------------------------------
    def get_channel_by_username(self, username: str) -> Optional[Channel]:
        """Get channel by username with joined posts"""
        with self.get_session() as session:
            # Использование joinedload('posts') загрузит связанные посты
            # в том же запросе, что и объект Channel           
            return session.query(Channel).options(joinedload(Channel.posts)).filter(Channel.username == username).first()
 
    def get_all_channels(self) -> List[Channel]:
        """Get all active channels with joined posts"""
        with self.get_session() as session:
            # Также обновляем этот метод для жадной загрузки
            return session.query(Channel).options(joinedload(Channel.posts)).filter(Channel.is_active == True).all()
# Global database manager instance
db_manager = DatabaseManager()