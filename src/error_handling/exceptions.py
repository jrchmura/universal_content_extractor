"""Custom exception classes for Universal Content Extractor."""


class UCEBaseException(Exception):
    """Base exception for Universal Content Extractor."""
    pass


class ConfigValidationError(UCEBaseException):
    """Raised when YAML configuration validation fails."""
    pass


class AuthenticationError(UCEBaseException):
    """Raised when authentication fails (token, OAuth, etc.)."""
    pass


class ConnectionError(UCEBaseException):
    """Raised when connection to data source fails."""
    pass


class BrowserConnectionError(ConnectionError):
    """Raised when CDP/WebSocket browser connection fails."""
    pass


class ExtractionError(UCEBaseException):
    """Raised when content extraction fails."""
    pass


class TenantIsolationViolation(UCEBaseException):
    """Raised when tenant isolation is violated."""
    pass


class QualityGateFailure(UCEBaseException):
    """Raised when content fails quality gate validation."""
    pass


class CheckpointRestoreError(UCEBaseException):
    """Raised when checkpoint restoration fails."""
    pass
