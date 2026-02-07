"""
AgentAction model for storing agent decisions and executed actions.
"""
from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, JSON, Text, Boolean
from sqlalchemy.orm import relationship
from app.db.base_class import Base
import datetime
from enum import Enum


class ActionType(str, Enum):
    """Types of agent actions."""
    AUTO_REPLY = "auto_reply"
    DRAFT_REPLY = "draft_reply"
    SCHEDULE_MEETING = "schedule_meeting"
    CREATE_TASK = "create_task"
    LABEL = "label"
    ARCHIVE = "archive"
    DELETE = "delete"
    MARK_READ = "mark_read"
    MARK_UNREAD = "mark_unread"
    STAR = "star"
    UNSTAR = "unstar"
    FORWARD = "forward"
    FLAG_URGENT = "flag_urgent"
    NO_ACTION = "no_action"


class ActionStatus(str, Enum):
    """Status of an agent action."""
    PENDING = "pending"
    APPROVED = "approved"
    EXECUTED = "executed"
    REJECTED = "rejected"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class AgentAction(Base):
    """Agent action/decision model."""
    
    __tablename__ = "agent_actions"
    
    id = Column(Integer, primary_key=True, index=True)
    email_id = Column(Integer, ForeignKey("emails.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Action details
    action_type = Column(String(50), nullable=False, index=True)
    status = Column(String(20), default=ActionStatus.PENDING.value, index=True)
    
    # Decision reasoning
    decision_reasoning = Column(Text, nullable=True)  # Why the agent chose this action
    confidence = Column(Float, nullable=False)  # 0.0 to 1.0
    
    # Action parameters (varies by action type)
    action_params = Column(JSON, default=dict)
    # Examples:
    # AUTO_REPLY: {"reply_text": "...", "reply_html": "...", "style_score": 0.85}
    # SCHEDULE_MEETING: {"title": "...", "datetime": "...", "attendees": [...], "calendar_event_id": "..."}
    # LABEL: {"labels_to_add": [...], "labels_to_remove": [...]}
    # CREATE_TASK: {"title": "...", "due_date": "...", "description": "..."}
    
    # Suggested reply (for AUTO_REPLY and DRAFT_REPLY)
    suggested_reply = Column(Text, nullable=True)
    suggested_reply_html = Column(Text, nullable=True)
    reply_style_match_score = Column(Float, nullable=True)  # How well it matches user's style
    
    # Execution details
    executed_at = Column(DateTime, nullable=True)
    execution_result = Column(JSON, nullable=True)  # Result/error details
    
    # Rollback support
    is_reversible = Column(Boolean, default=True)
    rollback_data = Column(JSON, nullable=True)  # Data needed to undo the action
    rolled_back_at = Column(DateTime, nullable=True)
    rollback_reason = Column(Text, nullable=True)
    
    # Automation rule reference
    triggered_by_rule_id = Column(Integer, ForeignKey("automation_rules.id"), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    
    # Relationships
    email = relationship("Email", back_populates="actions")
    user = relationship("User", back_populates="actions")
    triggered_by_rule = relationship("AutomationRule", back_populates="triggered_actions")
    
    def __repr__(self):
        return f"<AgentAction(id={self.id}, type={self.action_type}, status={self.status})>"

