"""
Classification schemas.
"""
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


class EntityExtractions(BaseModel):
    """Extracted entities from email."""
    people: List[str] = []
    organizations: List[str] = []
    dates: List[str] = []
    times: List[str] = []
    locations: List[str] = []
    money: List[str] = []
    emails: List[str] = []
    phone_numbers: List[str] = []


class ActionItem(BaseModel):
    """Extracted action item."""
    action: str
    deadline: Optional[str] = None
    assignee: Optional[str] = None
    priority: Optional[str] = None


class IntentExtraction(BaseModel):
    """Extracted intent from email."""
    primary_intent: str
    confidence: float
    secondary_intents: List[str] = []
    extracted_actions: List[ActionItem] = []


class ClassificationResponse(BaseModel):
    """Full classification response."""
    id: int
    email_id: int
    
    # Primary classification
    category: str
    confidence: float = Field(ge=0.0, le=1.0)
    
    # All category scores
    category_scores: Dict[str, float] = {}
    
    # NER
    extracted_entities: EntityExtractions
    
    # Intent
    primary_intent: Optional[str] = None
    intent_confidence: Optional[float] = None
    extracted_actions: List[ActionItem] = []
    
    # Urgency and priority
    urgency_score: float = Field(ge=0.0, le=1.0)
    priority_score: float = Field(ge=0.0, le=1.0)
    
    # Sentiment
    sentiment: Optional[str] = None
    sentiment_score: Optional[float] = None
    
    # Key phrases
    key_phrases: List[str] = []
    
    # Manual override
    is_manual_override: bool = False
    
    # Timestamps
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ClassificationOverride(BaseModel):
    """Manual classification override request."""
    category: str
    reason: Optional[str] = None


class ClassificationListResponse(BaseModel):
    """List of classifications with stats."""
    classifications: List[ClassificationResponse]
    total: int
    
    # Category distribution
    category_distribution: Dict[str, int]
    
    # Average confidence
    avg_confidence: float


class ClassificationStatsResponse(BaseModel):
    """Classification statistics."""
    total_classified: int
    category_distribution: Dict[str, int]
    avg_confidence_by_category: Dict[str, float]
    manual_overrides: int
    avg_processing_time_ms: Optional[float] = None


class BatchClassificationRequest(BaseModel):
    """Request to classify multiple emails."""
    email_ids: List[int]


class BatchClassificationResponse(BaseModel):
    """Response for batch classification."""
    success_count: int
    failed_count: int
    classifications: List[ClassificationResponse]
    errors: List[Dict[str, Any]] = []

