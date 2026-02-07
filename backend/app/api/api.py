"""
API Router - Aggregates all API endpoints.
"""
from fastapi import APIRouter

from app.api.endpoints import auth, inbox, emails, classifications, replies, actions, rules

api_router = APIRouter()

# Authentication
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])

# Inbox & Email Management
api_router.include_router(inbox.router, prefix="/inbox", tags=["Inbox"])
api_router.include_router(emails.router, prefix="/emails", tags=["Emails"])

# ML & Classification
api_router.include_router(classifications.router, prefix="/classifications", tags=["Classifications"])

# Agent Actions
api_router.include_router(actions.router, prefix="/actions", tags=["Agent Actions"])

# Reply Generation
api_router.include_router(replies.router, prefix="/replies", tags=["Replies"])

# Automation Rules
api_router.include_router(rules.router, prefix="/rules", tags=["Automation Rules"])
