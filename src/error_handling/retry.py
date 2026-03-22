"""Retry logic with exponential backoff for transient errors."""

import time
from typing import Callable, Any, Type, Tuple
from enum import Enum
from .exceptions import (
    AuthenticationError,
    ConnectionError,
    BrowserConnectionError,
    ExtractionError,
    TenantIsolationViolation,
    QualityGateFailure,
    CheckpointRestoreError
)


class ErrorType(Enum):
    """Error classification types."""
    TRANSIENT = "transient"      # Retry with backoff
    UNRECOVERABLE = "unrecoverable"  # Fail immediately


class ErrorClassifier:
    """
    Classifies errors as transient or unrecoverable.
    
    Transient errors: ConnectionError, BrowserConnectionError, ExtractionError
    Unrecoverable errors: AuthenticationError, TenantIsolationViolation, QualityGateFailure
    """
    
    # Transient errors that should be retried
    TRANSIENT_ERRORS: Tuple[Type[Exception], ...] = (
        ConnectionError,
        BrowserConnectionError,
        ExtractionError,
    )
    
    # Unrecoverable errors that should fail immediately
    UNRECOVERABLE_ERRORS: Tuple[Type[Exception], ...] = (
        AuthenticationError,
        TenantIsolationViolation,
        QualityGateFailure,
        CheckpointRestoreError,
    )
    
    @classmethod
    def classify(cls, error: Exception) -> ErrorType:
        """
        Classify error as transient or unrecoverable.
        
        Args:
            error: Exception to classify
            
        Returns:
            ErrorType.TRANSIENT or ErrorType.UNRECOVERABLE
        """
        if isinstance(error, cls.UNRECOVERABLE_ERRORS):
            return ErrorType.UNRECOVERABLE
        elif isinstance(error, cls.TRANSIENT_ERRORS):
            return ErrorType.TRANSIENT
        else:
            # Unknown errors default to transient (safer to retry)
            return ErrorType.TRANSIENT


class RetryHandler:
    """
    Handles retry logic with exponential backoff.
    
    Backoff sequence: 1s, 2s, 4s, 8s, 16s (max 5 attempts)
    """
    
    # Exponential backoff delays in seconds
    BACKOFF_DELAYS = [1, 2, 4, 8, 16]
    MAX_ATTEMPTS = 5
    
    def __init__(self, max_attempts: int = MAX_ATTEMPTS):
        """
        Initialize retry handler.
        
        Args:
            max_attempts: Maximum number of retry attempts (default: 5)
        """
        self.max_attempts = max_attempts
    
    def execute_with_retry(
        self,
        func: Callable[..., Any],
        *args,
        **kwargs
    ) -> Any:
        """
        Execute function with exponential backoff retry.
        
        Args:
            func: Function to execute
            *args: Positional arguments for func
            **kwargs: Keyword arguments for func
            
        Returns:
            Result of func execution
            
        Raises:
            Exception: Last exception if all retries exhausted or unrecoverable error
        """
        last_exception = None
        
        for attempt in range(self.max_attempts):
            try:
                return func(*args, **kwargs)
            
            except Exception as e:
                last_exception = e
                error_type = ErrorClassifier.classify(e)
                
                # Unrecoverable errors fail immediately without retry
                if error_type == ErrorType.UNRECOVERABLE:
                    raise
                
                # Transient errors retry with backoff
                if attempt < self.max_attempts - 1:
                    delay = self.BACKOFF_DELAYS[attempt]
                    time.sleep(delay)
                else:
                    # Last attempt exhausted, raise the exception
                    raise
        
        # Should never reach here, but raise last exception if we do
        if last_exception:
            raise last_exception
    
    def get_backoff_delay(self, attempt: int) -> int:
        """
        Get backoff delay for given attempt number.
        
        Args:
            attempt: Attempt number (0-indexed)
            
        Returns:
            Delay in seconds
        """
        if attempt < len(self.BACKOFF_DELAYS):
            return self.BACKOFF_DELAYS[attempt]
        else:
            return self.BACKOFF_DELAYS[-1]  # Return max delay


def graceful_degradation(func: Callable[..., Any]) -> Callable[..., Any]:
    """
    Decorator for graceful degradation on single-item failures.
    
    Logs error and continues processing instead of failing entire batch.
    
    Args:
        func: Function to wrap
        
    Returns:
        Wrapped function that handles single-item failures gracefully
    """
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            # Log error (in production, use proper logging)
            print(f"Single-item failure in {func.__name__}: {e}")
            return None  # Return None to indicate failure without stopping batch
    
    return wrapper
