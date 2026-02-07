# Models package
from app.models.user import User
from app.models.email import Email, EmailThread
from app.models.classification import Classification
from app.models.action import AgentAction
from app.models.audit_log import AuditLog
from app.models.automation_rule import AutomationRule
from app.models.style_embedding import StyleEmbedding

__all__ = [
    "User",
    "Email", 
    "EmailThread",
    "Classification",
    "AgentAction",
    "AuditLog",
    "AutomationRule",
    "StyleEmbedding"
]

