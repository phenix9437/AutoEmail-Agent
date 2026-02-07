"""
User schemas.
"""
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class UserBase(BaseModel):
    """Base user schema."""
    email: EmailStr
    name: Optional[str] = None
    picture: Optional[str] = None


class UserCreate(UserBase):
    """User creation schema."""
    pass


class UserUpdate(BaseModel):
    """User update schema."""
    name: Optional[str] = None
    picture: Optional[str] = None


class UserSettings(BaseModel):
    """User settings schema."""
    auto_reply_enabled: bool = False
    auto_label_enabled: bool = True
    auto_archive_spam: bool = False
    poll_interval_minutes: int = 5


class UserSettingsUpdate(BaseModel):
    """User settings update schema."""
    auto_reply_enabled: Optional[bool] = None
    auto_label_enabled: Optional[bool] = None
    auto_archive_spam: Optional[bool] = None
    poll_interval_minutes: Optional[int] = None


class UserResponse(UserBase):
    """User response schema."""
    id: int
    is_active: bool
    auto_reply_enabled: bool
    auto_label_enabled: bool
    auto_archive_spam: bool
    poll_interval_minutes: int
    created_at: datetime
    updated_at: datetime
    last_sync_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserStatsResponse(BaseModel):
    """User statistics response."""
    total_emails: int
    unread_emails: int
    emails_today: int
    actions_taken: int
    auto_replies_sent: int
    meetings_scheduled: int

