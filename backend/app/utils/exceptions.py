"""
Custom exception classes for the application.
"""
from typing import Optional, Any


class AppException(Exception):
    """Base application exception."""
    
    def __init__(
        self,
        message: str,
        status_code: int = 500,
        detail: Optional[Any] = None
    ):
        self.message = message
        self.status_code = status_code
        self.detail = detail
        super().__init__(self.message)


class AuthenticationError(AppException):
    """Authentication related errors."""
    
    def __init__(self, message: str = "Authentication failed", detail: Optional[Any] = None):
        super().__init__(message=message, status_code=401, detail=detail)


class AuthorizationError(AppException):
    """Authorization related errors."""
    
    def __init__(self, message: str = "Not authorized", detail: Optional[Any] = None):
        super().__init__(message=message, status_code=403, detail=detail)


class NotFoundError(AppException):
    """Resource not found errors."""
    
    def __init__(self, message: str = "Resource not found", detail: Optional[Any] = None):
        super().__init__(message=message, status_code=404, detail=detail)


class ValidationError(AppException):
    """Validation errors."""
    
    def __init__(self, message: str = "Validation failed", detail: Optional[Any] = None):
        super().__init__(message=message, status_code=422, detail=detail)


class GmailAPIError(AppException):
    """Gmail API related errors."""
    
    def __init__(self, message: str = "Gmail API error", detail: Optional[Any] = None):
        super().__init__(message=message, status_code=502, detail=detail)


class MLPipelineError(AppException):
    """ML Pipeline related errors."""
    
    def __init__(self, message: str = "ML processing error", detail: Optional[Any] = None):
        super().__init__(message=message, status_code=500, detail=detail)


class AgentError(AppException):
    """Agent decision/execution errors."""
    
    def __init__(self, message: str = "Agent error", detail: Optional[Any] = None):
        super().__init__(message=message, status_code=500, detail=detail)


class RateLimitError(AppException):
    """Rate limit exceeded errors."""
    
    def __init__(self, message: str = "Rate limit exceeded", detail: Optional[Any] = None):
        super().__init__(message=message, status_code=429, detail=detail)

