"""
Automation rule schemas.
"""
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class ConditionOperator(str, Enum):
    """Condition operators."""
    EQUALS = "equals"
    NOT_EQUALS = "not_equals"
    CONTAINS = "contains"
    NOT_CONTAINS = "not_contains"
    STARTS_WITH = "starts_with"
    ENDS_WITH = "ends_with"
    IN = "in"
    NOT_IN = "not_in"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    EXISTS = "exists"
    NOT_EXISTS = "not_exists"


class RuleCondition(BaseModel):
    """Rule condition."""
    type: str  # sender_email, sender_domain, subject_contains, etc.
    operator: ConditionOperator
    value: Any  # string, number, or list


class RuleAction(BaseModel):
    """Rule action."""
    type: str  # auto_reply, label, archive, etc.
    params: Dict[str, Any] = {}


class RuleCreate(BaseModel):
    """Rule creation request."""
    name: str
    description: Optional[str] = None
    conditions: List[RuleCondition]
    or_conditions: List[RuleCondition] = []
    actions: List[RuleAction]
    is_enabled: bool = True
    priority: int = 0
    stop_processing: bool = False
    require_approval: bool = False
    max_executions_per_day: Optional[int] = None


class RuleUpdate(BaseModel):
    """Rule update request."""
    name: Optional[str] = None
    description: Optional[str] = None
    conditions: Optional[List[RuleCondition]] = None
    or_conditions: Optional[List[RuleCondition]] = None
    actions: Optional[List[RuleAction]] = None
    is_enabled: Optional[bool] = None
    priority: Optional[int] = None
    stop_processing: Optional[bool] = None
    require_approval: Optional[bool] = None
    max_executions_per_day: Optional[int] = None


class RuleResponse(BaseModel):
    """Rule response schema."""
    id: int
    user_id: int
    
    name: str
    description: Optional[str] = None
    is_enabled: bool
    priority: int
    
    conditions: List[RuleCondition]
    or_conditions: List[RuleCondition] = []
    actions: List[RuleAction]
    
    stop_processing: bool
    require_approval: bool
    max_executions_per_day: Optional[int] = None
    
    # Statistics
    total_executions: int
    executions_today: int
    last_triggered_at: Optional[datetime] = None
    
    # Timestamps
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class RuleListResponse(BaseModel):
    """List of rules response."""
    rules: List[RuleResponse]
    total: int


class RuleToggleRequest(BaseModel):
    """Rule enable/disable request."""
    enabled: bool


class RuleTestRequest(BaseModel):
    """Test a rule against an email."""
    email_id: int


class RuleTestResponse(BaseModel):
    """Rule test result."""
    would_match: bool
    matched_conditions: List[str]
    unmatched_conditions: List[str]
    actions_would_execute: List[RuleAction]


class RuleStatsResponse(BaseModel):
    """Rule statistics."""
    total_rules: int
    enabled_rules: int
    disabled_rules: int
    total_executions: int
    executions_today: int
    most_triggered_rule: Optional[str] = None

