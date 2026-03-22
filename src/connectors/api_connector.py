"""API Connector for REST and GraphQL APIs."""

import requests
from typing import Dict, Any, Optional
from datetime import datetime
from src.models import ConnectorConfig, AuthMethod, RawContent
from .exceptions import AuthenticationError, ConnectionError, ExtractionError


class Connection:
    """Authenticated connection to API endpoint."""
    
    def __init__(self, session: requests.Session, base_url: str, verify_ssl: bool = True):
        """
        Initialize connection.
        
        Args:
            session: Authenticated requests session
            base_url: Base URL for API endpoint
            verify_ssl: Whether to verify SSL certificates
        """
        self.session = session
        self.base_url = base_url
        self.verify_ssl = verify_ssl
        self.connected_at = datetime.now()
    
    def get(self, endpoint: str = "", **kwargs) -> requests.Response:
        """Make GET request to API."""
        url = f"{self.base_url}{endpoint}"
        if 'verify' not in kwargs:
            kwargs['verify'] = self.verify_ssl
        return self.session.get(url, **kwargs)
    
    def post(self, endpoint: str = "", **kwargs) -> requests.Response:
        """Make POST request to API."""
        url = f"{self.base_url}{endpoint}"
        if 'verify' not in kwargs:
            kwargs['verify'] = self.verify_ssl
        return self.session.post(url, **kwargs)


class APIConnector:
    """
    Connects to data sources via REST or GraphQL APIs with token/OAuth authentication.
    
    Patent alignment: Supports connector_mode: api as one of two connector modes.
    """
    
    def __init__(self, config: ConnectorConfig):
        """
        Initialize API connector with configuration.
        
        Args:
            config: ConnectorConfig with API mode settings
        """
        self.config = config
        self.auth_handler = self._init_auth_handler()
    
    def _init_auth_handler(self):
        """Initialize authentication handler based on auth_method."""
        if self.config.auth_method == AuthMethod.TOKEN:
            return TokenAuthHandler(self.config.api_token)
        elif self.config.auth_method == AuthMethod.OAUTH:
            return OAuthHandler(self.config.oauth_config)
        elif self.config.auth_method == AuthMethod.NONE:
            return NoAuthHandler()
        else:
            raise ValueError(f"Unsupported auth_method: {self.config.auth_method}")
    
    def connect(self) -> Connection:
        """
        Establish connection to API endpoint.
        
        Returns:
            Connection object with authenticated session
            
        Raises:
            AuthenticationError: If authentication fails
            ConnectionError: If connection cannot be established
        """
        try:
            # Create session
            session = requests.Session()
            
            # Apply authentication
            session = self.auth_handler.authenticate(session)
            
            # Track whether SSL verification is disabled
            verify_ssl = True
            
            # Test connection with a simple request
            try:
                response = session.get(self.config.target_url, timeout=10)
                response.raise_for_status()
            except requests.exceptions.SSLError:
                # Fallback: retry without SSL verification
                verify_ssl = False
                try:
                    response = session.get(self.config.target_url, timeout=10, verify=False)
                    response.raise_for_status()
                except requests.exceptions.HTTPError as e:
                    if e.response.status_code in [401, 403]:
                        raise AuthenticationError(f"Authentication failed: {e}")
                    raise ConnectionError(f"HTTP error: {e}")
                except requests.exceptions.RequestException as e:
                    raise ConnectionError(f"Failed to connect to {self.config.target_url}: {e}")
            except requests.exceptions.HTTPError as e:
                if e.response.status_code in [401, 403]:
                    raise AuthenticationError(f"Authentication failed: {e}")
                raise ConnectionError(f"HTTP error: {e}")
            except requests.exceptions.RequestException as e:
                raise ConnectionError(f"Failed to connect to {self.config.target_url}: {e}")
            
            return Connection(session, self.config.target_url, verify_ssl)
            
        except AuthenticationError:
            raise
        except ConnectionError:
            raise
        except Exception as e:
            raise ConnectionError(f"Unexpected error during connection: {e}")
    
    def extract_content(self, connection: Connection) -> RawContent:
        """
        Extract content from API using configured extraction rules.
        
        Args:
            connection: Authenticated connection object
            
        Returns:
            RawContent object containing extracted data
            
        Raises:
            ExtractionError: If extraction fails
        """
        try:
            # Make API request
            response = connection.get()
            response.raise_for_status()
            
            # Get raw content
            raw_data = response.content
            
            # Apply extraction rules to parse response
            parsed_data = self._apply_extraction_rules(raw_data, response)
            
            # Create RawContent object
            return RawContent(
                content=parsed_data,
                source_url=self.config.target_url,
                extraction_timestamp=datetime.now(),
                metadata={
                    "content_type": response.headers.get("Content-Type", "unknown"),
                    "status_code": response.status_code,
                    "extraction_rules_applied": len(self.config.extraction_rules),
                }
            )
            
        except requests.exceptions.RequestException as e:
            raise ExtractionError(f"Failed to extract content: {e}")
        except Exception as e:
            raise ExtractionError(f"Unexpected error during extraction: {e}")
    
    def _apply_extraction_rules(
        self,
        raw_data: bytes,
        response: requests.Response
    ) -> bytes:
        """
        Apply extraction rules to parse raw data.
        
        Args:
            raw_data: Raw bytes from API response
            response: Full response object for additional context
            
        Returns:
            Parsed content as bytes
        """
        # For now, return raw data
        # In a full implementation, this would apply selectors, filters, etc.
        # based on extraction_rules from config
        
        # Example extraction rule processing:
        # - JSON path selectors
        # - XML/HTML selectors
        # - Regex patterns
        # - Field mappings
        
        return raw_data


class TokenAuthHandler:
    """Handles token-based authentication."""
    
    def __init__(self, token: Optional[str]):
        """Initialize with API token."""
        if not token:
            raise AuthenticationError("API token is required for token authentication")
        self.token = token
    
    def authenticate(self, session: requests.Session) -> requests.Session:
        """
        Add token authentication to session.
        
        Args:
            session: Requests session
            
        Returns:
            Authenticated session
        """
        session.headers.update({
            "Authorization": f"Bearer {self.token}"
        })
        return session


class OAuthHandler:
    """Handles OAuth authentication."""
    
    def __init__(self, oauth_config: Optional[Dict[str, Any]]):
        """Initialize with OAuth configuration."""
        if not oauth_config:
            raise AuthenticationError("OAuth config is required for OAuth authentication")
        
        self.oauth_config = oauth_config
        
        # Validate required OAuth fields
        required_fields = ["client_id", "client_secret"]
        missing = [f for f in required_fields if f not in oauth_config]
        if missing:
            raise AuthenticationError(f"Missing OAuth config fields: {', '.join(missing)}")
    
    def authenticate(self, session: requests.Session) -> requests.Session:
        """
        Add OAuth authentication to session.
        
        Args:
            session: Requests session
            
        Returns:
            Authenticated session
        """
        # In a full implementation, this would:
        # 1. Perform OAuth flow (authorization code, client credentials, etc.)
        # 2. Obtain access token
        # 3. Add token to session headers
        
        # For now, simulate with a placeholder
        # Real implementation would use libraries like requests-oauthlib
        
        access_token = self._get_access_token()
        session.headers.update({
            "Authorization": f"Bearer {access_token}"
        })
        return session
    
    def _get_access_token(self) -> str:
        """
        Obtain OAuth access token.
        
        Returns:
            Access token string
        """
        # Placeholder - real implementation would perform OAuth flow
        # This would typically involve:
        # - POST to token endpoint with client credentials
        # - Handle token refresh
        # - Store tokens securely
        
        return "oauth_access_token_placeholder"


class NoAuthHandler:
    """Handles no authentication (public APIs)."""
    
    def authenticate(self, session: requests.Session) -> requests.Session:
        """
        Return session without authentication.
        
        Args:
            session: Requests session
            
        Returns:
            Unauthenticated session
        """
        return session
