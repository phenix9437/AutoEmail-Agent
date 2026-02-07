"""
Email and EmailThread models for storing email data.
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.db.base_class import Base
import datetime


class EmailThread(Base):
    """Email thread/conversation model."""
    
    __tablename__ = "email_threads"
    
    id = Column(Integer, primary_key=True, index=True)
    gmail_thread_id = Column(String(255), unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    subject = Column(String(500), nullable=True)
    snippet = Column(Text, nullable=True)
    
    # Thread metadata
    message_count = Column(Integer, default=1)
    is_unread = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    last_message_at = Column(DateTime, nullable=True)
    
    # Relationships
    emails = relationship("Email", back_populates="thread", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<EmailThread(id={self.id}, subject={self.subject[:30] if self.subject else 'N/A'})>"


class Email(Base):
    """Individual email message model."""
    
    __tablename__ = "emails"
    
    id = Column(Integer, primary_key=True, index=True)
    gmail_message_id = Column(String(255), unique=True, index=True, nullable=False)
    gmail_thread_id = Column(String(255), index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    thread_id = Column(Integer, ForeignKey("email_threads.id"), nullable=True)
    
    # Email headers
    subject = Column(String(500), nullable=True)
    from_email = Column(String(255), nullable=False)
    from_name = Column(String(255), nullable=True)
    to_emails = Column(JSON, default=list)  # List of recipient emails
    cc_emails = Column(JSON, default=list)
    bcc_emails = Column(JSON, default=list)
    reply_to = Column(String(255), nullable=True)
    
    # Email content
    snippet = Column(Text, nullable=True)
    body_text = Column(Text, nullable=True)
    body_html = Column(Text, nullable=True)
    
    # Attachments metadata
    has_attachments = Column(Boolean, default=False)
    attachments = Column(JSON, default=list)  # List of {name, mimeType, size, id}
    
    # Gmail labels and status
    labels = Column(JSON, default=list)  # List of Gmail label IDs
    is_unread = Column(Boolean, default=True)
    is_starred = Column(Boolean, default=False)
    is_important = Column(Boolean, default=False)
    is_draft = Column(Boolean, default=False)
    is_sent = Column(Boolean, default=False)
    is_archived = Column(Boolean, default=False)
    is_deleted = Column(Boolean, default=False)
    
    # Timestamps
    received_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="emails")
    thread = relationship("EmailThread", back_populates="emails")
    classification = relationship("Classification", back_populates="email", uselist=False, cascade="all, delete-orphan")
    actions = relationship("AgentAction", back_populates="email", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Email(id={self.id}, subject={self.subject[:30] if self.subject else 'N/A'})>"

