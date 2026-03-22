"""Unit tests for RetryHandler and ErrorClassifier."""

import pytest
import time
from src.error_handling.retry import (
    RetryHandler,
    ErrorClassifier,
    ErrorType,
    graceful_degradation
)
from src.error_handling.exceptions import (
    AuthenticationError,
    ConnectionError,
    BrowserConnectionError,
    ExtractionError,
    TenantIsolationViolation,
    QualityGateFailure,
    CheckpointRestoreError
)


class TestErrorClassifier:
    """Test error classification."""
    
    def test_classify_transient_errors(self):
        """Test that transient errors are classified correctly."""
        assert ErrorClassifier.classify(ConnectionError()) == ErrorType.TRANSIENT
        assert ErrorClassifier.classify(BrowserConnectionError()) == ErrorType.TRANSIENT
        assert ErrorClassifier.classify(ExtractionError()) == ErrorType.TRANSIENT
    
    def test_classify_unrecoverable_errors(self):
        """Test that unrecoverable errors are classified correctly."""
        assert ErrorClassifier.classify(AuthenticationError()) == ErrorType.UNRECOVERABLE
        assert ErrorClassifier.classify(TenantIsolationViolation()) == ErrorType.UNRECOVERABLE
        assert ErrorClassifier.classify(QualityGateFailure()) == ErrorType.UNRECOVERABLE
        assert ErrorClassifier.classify(CheckpointRestoreError()) == ErrorType.UNRECOVERABLE
    
    def test_classify_unknown_error_as_transient(self):
        """Test that unknown errors default to transient."""
        assert ErrorClassifier.classify(ValueError()) == ErrorType.TRANSIENT


class TestRetryHandlerBackoff:
    """Test exponential backoff sequence."""
    
    def test_exponential_backoff_sequence(self):
        """Test that backoff delays follow 1s, 2s, 4s, 8s, 16s sequence."""
        handler = RetryHandler()
        
        expected_delays = [1, 2, 4, 8, 16]
        
        for attempt, expected_delay in enumerate(expected_delays):
            actual_delay = handler.get_backoff_delay(attempt)
            assert actual_delay == expected_delay
    
    def test_backoff_max_delay(self):
        """Test that backoff delay caps at 16 seconds."""
        handler = RetryHandler()
        
        # Attempt beyond max should return last delay
        assert handler.get_backoff_delay(10) == 16
        assert handler.get_backoff_delay(100) == 16
    
    def test_max_attempts_default(self):
        """Test that default max attempts is 5."""
        handler = RetryHandler()
        assert handler.max_attempts == 5


class TestRetryHandlerExecution:
    """Test retry execution logic."""
    
    def test_execute_with_retry_success_first_attempt(self):
        """Test successful execution on first attempt."""
        handler = RetryHandler()
        
        def success_func():
            return "success"
        
        result = handler.execute_with_retry(success_func)
        assert result == "success"
    
    def test_execute_with_retry_transient_error_eventually_succeeds(self):
        """Test that transient errors are retried until success."""
        handler = RetryHandler(max_attempts=3)
        
        attempt_count = [0]
        
        def flaky_func():
            attempt_count[0] += 1
            if attempt_count[0] < 3:
                raise ConnectionError("Transient failure")
            return "success"
        
        result = handler.execute_with_retry(flaky_func)
        assert result == "success"
        assert attempt_count[0] == 3
    
    def test_execute_with_retry_unrecoverable_error_fails_immediately(self):
        """Test that unrecoverable errors fail immediately without retry."""
        handler = RetryHandler()
        
        attempt_count = [0]
        
        def auth_fail_func():
            attempt_count[0] += 1
            raise AuthenticationError("Invalid credentials")
        
        with pytest.raises(AuthenticationError):
            handler.execute_with_retry(auth_fail_func)
        
        # Should only attempt once (no retries for unrecoverable)
        assert attempt_count[0] == 1
    
    def test_execute_with_retry_exhausts_attempts(self):
        """Test that retry exhausts max attempts for persistent transient errors."""
        handler = RetryHandler(max_attempts=3)
        
        attempt_count = [0]
        
        def always_fail_func():
            attempt_count[0] += 1
            raise ConnectionError("Persistent failure")
        
        with pytest.raises(ConnectionError):
            handler.execute_with_retry(always_fail_func)
        
        # Should attempt max_attempts times
        assert attempt_count[0] == 3
    
    def test_execute_with_retry_timing(self):
        """Test that retry delays are applied correctly."""
        handler = RetryHandler(max_attempts=3)
        
        attempt_count = [0]
        start_time = time.time()
        
        def timed_fail_func():
            attempt_count[0] += 1
            if attempt_count[0] < 3:
                raise ConnectionError("Transient")
            return "success"
        
        result = handler.execute_with_retry(timed_fail_func)
        elapsed = time.time() - start_time
        
        # Should have delays of 1s + 2s = 3s minimum
        assert elapsed >= 3.0
        assert result == "success"


class TestGracefulDegradation:
    """Test graceful degradation decorator."""
    
    def test_graceful_degradation_returns_none_on_error(self):
        """Test that decorator returns None on error instead of raising."""
        
        @graceful_degradation
        def failing_func():
            raise ValueError("Test error")
        
        result = failing_func()
        assert result is None
    
    def test_graceful_degradation_returns_value_on_success(self):
        """Test that decorator returns value on success."""
        
        @graceful_degradation
        def success_func():
            return "success"
        
        result = success_func()
        assert result == "success"
