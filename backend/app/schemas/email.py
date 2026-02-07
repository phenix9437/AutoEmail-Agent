"""
Email schemas.
"""
from pydantic import BaseModel, EmailStr
from typing import Optional, List, Dict, Any
from datetime import datetime


class EmailBase(BaseModel):
    """Base email schema."""
    subject: Optional[str] = None
    from_email: str
    from_name: Optional[str] = None
    to_emails: List[str] = []
    cc_emails: List[str] = []


class EmailCreate(EmailBase):
    """Email creation schema (for sending)."""
    body_text: Optional[str] = None
    body_html: Optional[str] = None
    reply_to_message_id: Optional[str] = None  # For replies
    thread_id: Optional[str] = None


class EmailUpdate(BaseModel):
    """Email update schema."""
    is_unread: Optional[bool] = None
    is_starred: Optional[bool] = None
    is_archived: Optional[bool] = None
    labels: Optional[List[str]] = None


class AttachmentInfo(BaseModel):
    """Attachment metadata."""
    name: str
    mime_type: str
    size: int
    attachment_id: str


class ClassificationSummary(BaseModel):
    """Embedded classification summary."""
    category: str
    confidence: float
    urgency_score: float
    primary_intent: Optional[str] = None

    class Config:
        from_attributes = True


class EmailResponse(BaseModel):
    """Email response schema."""
    id: int
    gmail_message_id: str
    gmail_thread_id: str
    
    subject: Optional[str] = None
    from_email: str
    from_name: Optional[str] = None
    to_emails: List[str] = []
    cc_emails: List[str] = []
    
    snippet: Optional[str] = None
    body_text: Optional[str] = None
    body_html: Optional[str] = None
    
    has_attachments: bool = False
    attachments: List[AttachmentInfo] = []
    
    labels: List[str] = []
    is_unread: bool = True
    is_starred: bool = False
    is_important: bool = False
    is_archived: bool = False
    
    received_at: Optional[datetime] = None
    created_at: datetime
    
    # Embedded classification (if available)
    classification: Optional[ClassificationSummary] = None

    class Config:
        from_attributes = True


class EmailListResponse(BaseModel):
    """Paginated email list response."""
    emails: List[EmailResponse]
    total: int
    page: int
    page_size: int
    has_more: bool


class EmailThreadResponse(BaseModel):
    """Email thread response."""
    id: int
    gmail_thread_id: str
    subject: Optional[str] = None
    snippet: Optional[str] = None
    message_count: int
    is_unread: bool
    last_message_at: Optional[datetime] = None
    emails: List[EmailResponse] = []

    class Config:
        from_attributes = True


class EmailSyncRequest(BaseModel):
    """Email sync request."""
    full_sync: bool = False
    max_results: int = 100


class EmailSyncResponse(BaseModel):
    """Email sync response."""
    synced_count: int
    new_emails: int
    updated_emails: int
    sync_time: datetime


class InboxStatsResponse(BaseModel):
    """Inbox statistics response."""
    total_emails: int
    unread_count: int
    starred_count: int
    
    # Category counts
    category_counts: Dict[str, int]
    
    # Recent activity
    emails_today: int
    emails_this_week: int
    
    # Last sync info
    last_sync_at: Optional[datetime] = None


class SendEmailRequest(BaseModel):
    """Send email request."""
    to: List[EmailStr]
    cc: Optional[List[EmailStr]] = None
    bcc: Optional[List[EmailStr]] = None
    subject: str
    body_text: Optional[str] = None
    body_html: Optional[str] = None
    reply_to_message_id: Optional[str] = None
    thread_id: Optional[str] = None


class SendEmailResponse(BaseModel):
    """Send email response."""
    success: bool
    message_id: Optional[str] = None
    thread_id: Optional[str] = None
    error: Optional[str] = None

