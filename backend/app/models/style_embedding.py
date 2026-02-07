"""
StyleEmbedding model for storing user writing style vectors.
"""
from sqlalchemy import Column, Integer, String, DateTime, Float, ForeignKey, JSON, Text
from sqlalchemy.orm import relationship
from app.db.base_class import Base
import datetime


class StyleEmbedding(Base):
    """User writing style embedding from sent emails."""
    
    __tablename__ = "style_embeddings"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Source email reference
    source_email_id = Column(String(255), nullable=True)  # Gmail message ID
    
    # Embedding vector (stored as JSON array)
    embedding = Column(JSON, nullable=False)  # List of floats
    embedding_model = Column(String(100), nullable=True)  # e.g., "text-embedding-3-small"
    embedding_dimension = Column(Integer, nullable=True)  # e.g., 1536
    
    # Style characteristics
    style_features = Column(JSON, default=dict)
    # Structure: {
    #   "avg_sentence_length": 15.5,
    #   "formality_score": 0.7,
    #   "vocabulary_richness": 0.6,
    #   "common_phrases": ["Best regards", "Thank you for", ...],
    #   "tone": "professional",
    #   "punctuation_style": {...}
    # }
    
    # Email metadata
    email_subject = Column(String(500), nullable=True)
    email_length = Column(Integer, nullable=True)  # Character count
    email_type = Column(String(50), nullable=True)  # reply, forward, compose
    
    # Quality score (for weighting in aggregation)
    quality_score = Column(Float, default=1.0)  # 0.0 to 1.0
    
    # Timestamps
    email_sent_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="style_embeddings")
    
    def __repr__(self):
        return f"<StyleEmbedding(id={self.id}, user_id={self.user_id})>"

