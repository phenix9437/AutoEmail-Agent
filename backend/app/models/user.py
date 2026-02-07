"""
User model for storing user data and OAuth tokens.
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text
from sqlalchemy.orm import relationship
from app.db.base_class import Base
import datetime


class User(Base):
    """User model with OAuth credentials and settings."""
    
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=True)
    picture = Column(String(500), nullable=True)
    
    # OAuth tokens (encrypted)
    oauth_token = Column(Text, nullable=True)
    refresh_token = Column(Text, nullable=True)
    token_expiry = Column(DateTime, nullable=True)
    
    # User settings
    is_active = Column(Boolean, default=True)
    auto_reply_enabled = Column(Boolean, default=False)
    auto_label_enabled = Column(Boolean, default=True)
    auto_archive_spam = Column(Boolean, default=False)
    poll_interval_minutes = Column(Integer, default=5)
    
    # Style learning
    style_vector = Column(Text, nullable=True)  # JSON serialized embedding
    style_last_updated = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    last_sync_at = Column(DateTime, nullable=True)
    
    # Relationships
    emails = relationship("Email", back_populates="user", cascade="all, delete-orphan")
    actions = relationship("AgentAction", back_populates="user", cascade="all, delete-orphan")
    audit_logs = relationship("AuditLog", back_populates="user", cascade="all, delete-orphan")
    automation_rules = relationship("AutomationRule", back_populates="user", cascade="all, delete-orphan")
    style_embeddings = relationship("StyleEmbedding", back_populates="user", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<User(id={self.id}, email={self.email})>"
