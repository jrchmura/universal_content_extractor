"""Connectors for Universal Content Extractor."""

from .api_connector import APIConnector, Connection
from .browser_connector import BrowserSessionConnector
from .exceptions import AuthenticationError, ConnectionError, ExtractionError, BrowserConnectionError, ConfigurationError

__all__ = [
    "APIConnector",
    "Connection",
    "BrowserSessionConnector",
    "AuthenticationError",
    "ConnectionError",
    "ExtractionError",
    "BrowserConnectionError",
    "ConfigurationError",
]
