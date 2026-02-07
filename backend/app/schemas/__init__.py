# Schemas package
from app.schemas.auth import Token, TokenData, UserLogin, GoogleAuthCallback
from app.schemas.user import UserCreate, UserUpdate, UserResponse, UserSettings
from app.schemas.email import (
    EmailCreate, EmailUpdate, EmailResponse, EmailListResponse,
    EmailThreadResponse, EmailSyncRequest
)
from app.schemas.classification import (
    ClassificationResponse, ClassificationOverride, 
    EntityExtractions, IntentExtraction
)
from app.schemas.action import (
    ActionCreate, ActionResponse, ActionApproval,
    ActionRollback, SuggestedReplyResponse
)
from app.schemas.rule import (
    RuleCreate, RuleUpdate, RuleResponse, RuleCondition, RuleAction
)

__all__ = [
    # Auth
    "Token", "TokenData", "UserLogin", "GoogleAuthCallback",
    # User
    "UserCreate", "UserUpdate", "UserResponse", "UserSettings",
    # Email
    "EmailCreate", "EmailUpdate", "EmailResponse", "EmailListResponse",
    "EmailThreadResponse", "EmailSyncRequest",
    # Classification
    "ClassificationResponse", "ClassificationOverride",
    "EntityExtractions", "IntentExtraction",
    # Action
    "ActionCreate", "ActionResponse", "ActionApproval",
    "ActionRollback", "SuggestedReplyResponse",
    # Rule
    "RuleCreate", "RuleUpdate", "RuleResponse", "RuleCondition", "RuleAction",
]

