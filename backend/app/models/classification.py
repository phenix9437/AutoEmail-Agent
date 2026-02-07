"""
Classification model for storing email ML classification results.
"""
from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, JSON, Text, Boolean
from sqlalchemy.orm import relationship
from app.db.base_class import Base
import datetime
from enum import Enum


class EmailCategory(str, Enum):
    """Email classification categories."""
    SPAM = "spam"
    URGENT = "urgent"
    MEETING = "meeting"
    TASK = "task"
    TICKET = "ticket"
    INFORMATIONAL = "informational"
    PERSONAL = "personal"
    PROMOTIONAL = "promotional"


class Classification(Base):
    """Email classification results from ML pipeline."""
    
    __tablename__ = "classifications"
    
    id = Column(Integer, primary_key=True, index=True)
    email_id = Column(Integer, ForeignKey("emails.id"), unique=True, nullable=False)
    
    # Primary classification
    category = Column(String(50), nullable=False, index=True)
    confidence = Column(Float, nullable=False)  # 0.0 to 1.0
    
    # Secondary classification scores (all categories)
    category_scores = Column(JSON, default=dict)  # {category: score}
    
    # NER extractions
    extracted_entities = Column(JSON, default=dict)
    # Structure: {
    #   "people": ["John Doe", "Jane Smith"],
    #   "organizations": ["Acme Corp"],
    #   "dates": ["2024-01-15", "next Monday"],
    #   "times": ["3:00 PM", "morning"],
    #   "locations": ["New York"],
    #   "money": ["$500"],
    #   "emails": ["john@example.com"],
    #   "phone_numbers": ["+1-555-123-4567"]
    # }
    
    # Intent extraction
    primary_intent = Column(String(100), nullable=True)  # e.g., "schedule_meeting", "request_info", "complaint"
    intent_confidence = Column(Float, nullable=True)
    extracted_actions = Column(JSON, default=list)  # List of action items
    # Structure: [
    #   {"action": "Review document", "deadline": "2024-01-15", "assignee": "me"},
    #   {"action": "Send report", "deadline": null, "assignee": "John"}
    # ]
    
    # Urgency and priority
    urgency_score = Column(Float, default=0.5)  # 0.0 to 1.0
    priority_score = Column(Float, default=0.5)  # 0.0 to 1.0
    
    # Sentiment
    sentiment = Column(String(20), nullable=True)  # positive, negative, neutral
    sentiment_score = Column(Float, nullable=True)  # -1.0 to 1.0
    
    # Key phrases
    key_phrases = Column(JSON, default=list)
    
    # Manual override flag
    is_manual_override = Column(Boolean, default=False)
    override_reason = Column(Text, nullable=True)
    
    # Model metadata
    model_version = Column(String(50), nullable=True)
    processing_time_ms = Column(Integer, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)
    
    # Relationships
    email = relationship("Email", back_populates="classification")
    
    def __repr__(self):
        return f"<Classification(email_id={self.email_id}, category={self.category}, confidence={self.confidence:.2f})>"

