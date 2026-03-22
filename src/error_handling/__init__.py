"""Error handling infrastructure for Universal Content Extractor."""

from .exceptions import (
    ConfigValidationError,
    AuthenticationError,
    ConnectionError,
    BrowserConnectionError,
    ExtractionError,
    TenantIsolationViolation,
    QualityGateFailure,
    CheckpointRestoreError
)
from .retry import RetryHandler, ErrorClassifier

__all__ = [
    'ConfigValidationError',
    'AuthenticationError',
    'ConnectionError',
    'BrowserConnectionError',
    'ExtractionError',
    'TenantIsolationViolation',
    'QualityGateFailure',
    'CheckpointRestoreError',
    'RetryHandler',
    'ErrorClassifier'
]
