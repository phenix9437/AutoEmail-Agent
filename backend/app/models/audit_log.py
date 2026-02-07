"""
AuditLog model for tracking all system activities.
"""
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from app.db.base_class import Base
import datetime
from enum import Enum


class AuditEventType(str, Enum):
    """Types of audit events."""
    # Authentication
    USER_LOGIN = "user_login"
    USER_LOGOUT = "user_logout"
    TOKEN_REFRESH = "token_refresh"
    
    # Email operations
    EMAIL_SYNC = "email_sync"
    EMAIL_READ = "email_read"
    EMAIL_SENT = "email_sent"
    EMAIL_DELETED = "email_deleted"
    EMAIL_ARCHIVED = "email_archived"
    EMAIL_LABELED = "email_labeled"
    
    # Agent actions
    AGENT_DECISION = "agent_decision"
    AGENT_ACTION_EXECUTED = "agent_action_executed"
    AGENT_ACTION_FAILED = "agent_action_failed"
    AGENT_ACTION_ROLLED_BACK = "agent_action_rolled_back"
    
    # Classification
    EMAIL_CLASSIFIED = "email_classified"
    CLASSIFICATION_OVERRIDE = "classification_override"
    
    # Automation rules
    RULE_CREATED = "rule_created"
    RULE_UPDATED = "rule_updated"
    RULE_DELETED = "rule_deleted"
    RULE_TRIGGERED = "rule_triggered"
    
    # Settings
    SETTINGS_UPDATED = "settings_updated"
    
    # System
    SYSTEM_ERROR = "system_error"
    RATE_LIMIT_HIT = "rate_limit_hit"


class AuditLog(Base):
    """Audit log for tracking all system activities."""
    
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True)  # Nullable for system events
    
    # Event details
    event_type = Column(String(50), nullable=False, index=True)
    event_description = Column(Text, nullable=True)
    
    # Associated resources
    resource_type = Column(String(50), nullable=True)  # email, action, rule, etc.
    resource_id = Column(Integer, nullable=True)
    
    # Event data
    event_data = Column(JSON, default=dict)  # Detailed event payload
    
    # Request context
    ip_address = Column(String(45), nullable=True)  # IPv6 compatible
    user_agent = Column(String(500), nullable=True)
    request_id = Column(String(100), nullable=True)
    
    # Status
    status = Column(String(20), default="success")  # success, failure, warning
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.datetime.utcnow, index=True)
    
    # Relationships
    user = relationship("User", back_populates="audit_logs")
    
    def __repr__(self):
        return f"<AuditLog(id={self.id}, event={self.event_type}, user_id={self.user_id})>"

