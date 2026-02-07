"""
Authentication schemas.
"""
from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime


class Token(BaseModel):
    """JWT token response."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    refresh_token: Optional[str] = None


class TokenData(BaseModel):
    """Token payload data."""
    user_id: int
    email: str
    exp: datetime


class UserLogin(BaseModel):
    """User login request (for non-OAuth flows)."""
    email: EmailStr
    password: str


class GoogleAuthCallback(BaseModel):
    """Google OAuth callback data."""
    code: str
    state: Optional[str] = None


class GoogleAuthURL(BaseModel):
    """Google OAuth authorization URL response."""
    url: str
    state: str


class AuthResponse(BaseModel):
    """Authentication response with user info."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: "UserBasic"


class UserBasic(BaseModel):
    """Basic user info for auth response."""
    id: int
    email: str
    name: Optional[str] = None
    picture: Optional[str] = None

    class Config:
        from_attributes = True


# Update forward reference
AuthResponse.model_rebuild()

