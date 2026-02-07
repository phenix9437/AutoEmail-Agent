# Import Base class
from app.db.base_class import Base

# Import all models here to ensure they are registered with SQLAlchemy
from app.models.user import User
from app.models.email import Email, EmailThread
from app.models.classification import Classification
from app.models.action import AgentAction
from app.models.audit_log import AuditLog
from app.models.automation_rule import AutomationRule
from app.models.style_embedding import StyleEmbedding
