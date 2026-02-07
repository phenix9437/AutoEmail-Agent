"""
Action schemas.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class ActionTypeEnum(str, Enum):
    """Action type enumeration."""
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


class ActionStatusEnum(str, Enum):
    """Action status enumeration."""
    PENDING = "pending"
    APPROVED = "approved"
    EXECUTED = "executed"
    REJECTED = "rejected"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"


class ActionCreate(BaseModel):
    """Action creation request."""
    action_type: ActionTypeEnum
    email_id: int
    action_params: Dict[str, Any] = {}


class ActionApproval(BaseModel):
    """Action approval/rejection request."""
    approved: bool
    modified_params: Optional[Dict[str, Any]] = None
    rejection_reason: Optional[str] = None


class ActionRollback(BaseModel):
    """Action rollback request."""
    reason: str


class SuggestedReplyResponse(BaseModel):
    """Suggested reply response."""
    email_id: int
    suggested_reply: str
    suggested_reply_html: Optional[str] = None
    style_match_score: float = Field(ge=0.0, le=1.0)
    confidence: float = Field(ge=0.0, le=1.0)
    
    # Alternative suggestions
    alternatives: List[str] = []
    
    # Metadata
    tone: str = "professional"
    estimated_length: str = "medium"


class ActionResponse(BaseModel):
    """Action response schema."""
    id: int
    email_id: int
    user_id: int
    
    action_type: str
    status: str
    
    decision_reasoning: Optional[str] = None
    confidence: float = Field(ge=0.0, le=1.0)
    
    action_params: Dict[str, Any] = {}
    
    # Reply specific
    suggested_reply: Optional[str] = None
    suggested_reply_html: Optional[str] = None
    reply_style_match_score: Optional[float] = None
    
    # Execution
    executed_at: Optional[datetime] = None
    execution_result: Optional[Dict[str, Any]] = None
    
    # Rollback
    is_reversible: bool = True
    rolled_back_at: Optional[datetime] = None
    rollback_reason: Optional[str] = None
    
    # Rule reference
    triggered_by_rule_id: Optional[int] = None
    
    # Timestamps
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ActionListResponse(BaseModel):
    """Paginated action list response."""
    actions: List[ActionResponse]
    total: int
    page: int
    page_size: int
    has_more: bool


class ActionTimelineEntry(BaseModel):
    """Timeline entry for action history."""
    id: int
    action_type: str
    status: str
    email_subject: Optional[str] = None
    email_from: Optional[str] = None
    decision_reasoning: Optional[str] = None
    confidence: float
    created_at: datetime
    executed_at: Optional[datetime] = None


class ActionTimelineResponse(BaseModel):
    """Timeline of agent actions."""
    entries: List[ActionTimelineEntry]
    total: int


class ActionStatsResponse(BaseModel):
    """Action statistics."""
    total_actions: int
    actions_by_type: Dict[str, int]
    actions_by_status: Dict[str, int]
    avg_confidence: float
    auto_approved_rate: float
    rollback_rate: float


class AgentConfidenceResponse(BaseModel):
    """Agent confidence scores for an email."""
    email_id: int
    overall_confidence: float = Field(ge=0.0, le=1.0)
    
    # Confidence breakdown
    classification_confidence: float
    intent_confidence: float
    reply_confidence: Optional[float] = None
    
    # Recommended action
    recommended_action: str
    action_confidence: float
    
    # Risk assessment
    risk_level: str  # low, medium, high
    requires_approval: bool
    
    # Reasoning
    reasoning: str

