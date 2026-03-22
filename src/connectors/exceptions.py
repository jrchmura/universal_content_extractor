"""Exception classes for connectors."""


class AuthenticationError(Exception):
    """Raised when authentication fails."""
    pass


class ConnectionError(Exception):
    """Raised when connection cannot be established."""
    pass


class ExtractionError(Exception):
    """Raised when content extraction fails."""
    pass


class BrowserConnectionError(Exception):
    """Raised when CDP connection fails."""
    pass


class ConfigurationError(Exception):
    """Raised when configuration is invalid."""
    pass
