"""
AutomationRule model for user-defined email automation rules.
"""
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from app.db.base_class import Base
import datetime
from enum import Enum


class RuleConditionType(str, Enum):
    """Types of rule conditions."""
    SENDER_EMAIL = "sender_email"
    SENDER_DOMAIN = "sender_domain"
    SUBJECT_CONTAINS = "subject_contains"
    BODY_CONTAINS = "body_contains"
    HAS_ATTACHMENT = "has_attachment"
    CATEGORY = "category"
    URGENCY_ABOVE = "urgency_above"
    URGENCY_BELOW = "urgency_below"
    LABEL_IS = "label_is"
    IS_UNREAD = "is_unread"


class RuleActionType(str, Enum):
    """Types of rule actions."""
    AUTO_REPLY = "auto_reply"
    DRAFT_REPLY = "draft_reply"
    LABEL = "label"
    ARCHIVE = "archive"
    DELETE = "delete"
    MARK_READ = "mark_read"
    STAR = "star"
    FORWARD = "forward"
    CREATE_TASK = "create_task"
    SCHEDULE_MEETING = "schedule_meeting"
    FLAG_URGENT = "flag_urgent"


class AutomationRule(Base):
    """User-defined automation rule."""
    
    __tablename__ = "automation_rules"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Rule metadata
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    is_enabled = Column(Boolean, default=True, index=True)
    priority = Column(Integer, default=0)  # Higher = runs first
    
    # Conditions (all must match - AND logic)
    conditions = Column(JSON, default=list)
    # Structure: [
    #   {"type": "sender_domain", "operator": "equals", "value": "company.com"},
    #   {"type": "category", "operator": "in", "value": ["urgent", "task"]},
    #   {"type": "urgency_above", "operator": "gte", "value": 0.7}
    # ]
    
    # Alternative conditions (any must match - OR logic with main conditions)
    or_conditions = Column(JSON, default=list)
    
    # Actions to execute
    actions = Column(JSON, default=list)
    # Structure: [
    #   {"type": "label", "params": {"labels": ["Work", "Important"]}},
    #   {"type": "auto_reply", "params": {"template": "out_of_office"}},
    #   {"type": "forward", "params": {"to": "team@company.com"}}
    # ]
    
    # Execution settings
    stop_processing = Column(Boolean, default=False)  # Stop other rules after this one
    require_approval = Column(Boolean, default=False)  # Require human approval before execution
    
    # Rate limiting
    max_executions_per_day = Column(Integer, nullable=True)
    executions_today = Column(Integer, default=0)
    last_execution_date = Column(DateTime, nullable=True)
    
    # Statistics
    total_executions = Column(Integer, default=0)
    last_triggered_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="automation_rules")
    triggered_actions = relationship("AgentAction", back_populates="triggered_by_rule")
    
    def __repr__(self):
        return f"<AutomationRule(id={self.id}, name={self.name}, enabled={self.is_enabled})>"

