"""Unit tests for APIConnector."""

import pytest
import responses
from datetime import datetime
from src.connectors import APIConnector, Connection, AuthenticationError, ConnectionError, ExtractionError
from src.models import ConnectorConfig, ConnectorMode, AuthMethod, DestinationType


@pytest.fixture
def token_config():
    """Configuration with token authentication."""
    return ConnectorConfig(
        source_name="test-api",
        connector_mode=ConnectorMode.API,
        target_url="https://api.example.com/data",
        auth_method=AuthMethod.TOKEN,
        api_token="test-token-123",
        extraction_rules=[{"selector": "data", "type": "json"}],
        tenant_id="550e8400-e29b-41d4-a716-446655440000",
        layer_target=1,
        output_destination=DestinationType.S3,
        output_path="/brains/L1/",
    )


@pytest.fixture
def oauth_config():
    """Configuration with OAuth authentication."""
    return ConnectorConfig(
        source_name="test-oauth-api",
        connector_mode=ConnectorMode.API,
        target_url="https://api.example.com/data",
        auth_method=AuthMethod.OAUTH,
        oauth_config={
            "client_id": "test-client-id",
            "client_secret": "test-client-secret",
        },
        extraction_rules=[{"selector": "data", "type": "json"}],
        tenant_id="550e8400-e29b-41d4-a716-446655440000",
        layer_target=1,
        output_destination=DestinationType.S3,
        output_path="/brains/L1/",
    )


@pytest.fixture
def no_auth_config():
    """Configuration with no authentication."""
    return ConnectorConfig(
        source_name="test-public-api",
        connector_mode=ConnectorMode.API,
        target_url="https://api.example.com/public",
        auth_method=AuthMethod.NONE,
        extraction_rules=[{"selector": "data", "type": "json"}],
        tenant_id="550e8400-e29b-41d4-a716-446655440000",
        layer_target=1,
        output_destination=DestinationType.S3,
        output_path="/brains/L1/",
    )


class TestAPIConnectorInitialization:
    """Test APIConnector initialization."""
    
    def test_init_with_token_auth(self, token_config):
        """Test initialization with token authentication."""
        connector = APIConnector(token_config)
        
        assert connector.config == token_config
        assert connector.auth_handler is not None
    
    def test_init_with_oauth(self, oauth_config):
        """Test initialization with OAuth authentication."""
        connector = APIConnector(oauth_config)
        
        assert connector.config == oauth_config
        assert connector.auth_handler is not None
    
    def test_init_with_no_auth(self, no_auth_config):
        """Test initialization with no authentication."""
        connector = APIConnector(no_auth_config)
        
        assert connector.config == no_auth_config
        assert connector.auth_handler is not None


class TestTokenAuthentication:
    """Test token authentication flow."""
    
    @responses.activate
    def test_token_auth_success(self, token_config):
        """Test successful token authentication."""
        responses.add(
            responses.GET,
            "https://api.example.com/data",
            json={"status": "ok"},
            status=200
        )
        
        connector = APIConnector(token_config)
        connection = connector.connect()
        
        assert isinstance(connection, Connection)
        assert connection.base_url == "https://api.example.com/data"
        assert "Authorization" in connection.session.headers
        assert connection.session.headers["Authorization"] == "Bearer test-token-123"
    
    @responses.activate
    def test_token_auth_failure(self, token_config):
        """Test token authentication failure."""
        responses.add(
            responses.GET,
            "https://api.example.com/data",
            json={"error": "Unauthorized"},
            status=401
        )
        
        connector = APIConnector(token_config)
        
        with pytest.raises(AuthenticationError) as exc_info:
            connector.connect()
        
        assert "Authentication failed" in str(exc_info.value)
    
    def test_token_auth_missing_token(self):
        """Test token authentication with missing token."""
        from src.connectors.api_connector import TokenAuthHandler
        
        with pytest.raises(AuthenticationError) as exc_info:
            TokenAuthHandler(None)
        
        assert "API token is required" in str(exc_info.value)


class TestOAuthAuthentication:
    """Test OAuth authentication flow."""
    
    @responses.activate
    def test_oauth_success(self, oauth_config):
        """Test successful OAuth authentication."""
        responses.add(
            responses.GET,
            "https://api.example.com/data",
            json={"status": "ok"},
            status=200
        )
        
        connector = APIConnector(oauth_config)
        connection = connector.connect()
        
        assert isinstance(connection, Connection)
        assert "Authorization" in connection.session.headers
    
    def test_oauth_missing_config(self):
        """Test OAuth with missing configuration."""
        from src.connectors.api_connector import OAuthHandler
        
        with pytest.raises(AuthenticationError) as exc_info:
            OAuthHandler(None)
        
        assert "OAuth config is required" in str(exc_info.value)
    
    def test_oauth_missing_required_fields(self):
        """Test OAuth with missing required fields."""
        from src.connectors.api_connector import OAuthHandler
        
        with pytest.raises(AuthenticationError) as exc_info:
            OAuthHandler({"client_id": "test"})  # Missing client_secret
        
        assert "Missing OAuth config fields" in str(exc_info.value)
        assert "client_secret" in str(exc_info.value)


class TestConnectionErrors:
    """Test connection error handling."""
    
    @responses.activate
    def test_connection_timeout(self, token_config):
        """Test connection timeout handling."""
        import requests
        responses.add(
            responses.GET,
            "https://api.example.com/data",
            body=requests.exceptions.Timeout("Connection timeout")
        )
        
        connector = APIConnector(token_config)
        
        with pytest.raises(ConnectionError) as exc_info:
            connector.connect()
        
        assert "Failed to connect" in str(exc_info.value)
    
    @responses.activate
    def test_http_error(self, token_config):
        """Test HTTP error handling."""
        responses.add(
            responses.GET,
            "https://api.example.com/data",
            json={"error": "Server error"},
            status=500
        )
        
        connector = APIConnector(token_config)
        
        with pytest.raises(ConnectionError) as exc_info:
            connector.connect()
        
        assert "HTTP error" in str(exc_info.value)


class TestContentExtraction:
    """Test content extraction."""
    
    @responses.activate
    def test_extract_content_success(self, token_config):
        """Test successful content extraction."""
        # Mock connection request
        responses.add(
            responses.GET,
            "https://api.example.com/data",
            json={"data": "test content"},
            status=200,
            headers={"Content-Type": "application/json"}
        )
        
        connector = APIConnector(token_config)
        connection = connector.connect()
        
        # Mock extraction request
        responses.add(
            responses.GET,
            "https://api.example.com/data",
            json={"data": "test content"},
            status=200,
            headers={"Content-Type": "application/json"}
        )
        
        raw_content = connector.extract_content(connection)
        
        assert raw_content.source_url == "https://api.example.com/data"
        assert isinstance(raw_content.extraction_timestamp, datetime)
        assert raw_content.metadata["content_type"] == "application/json"
        assert raw_content.metadata["status_code"] == 200
        assert len(raw_content.content) > 0
    
    @responses.activate
    def test_extract_content_with_extraction_rules(self, token_config):
        """Test content extraction with extraction rules applied."""
        responses.add(
            responses.GET,
            "https://api.example.com/data",
            json={"status": "ok"},
            status=200
        )
        
        connector = APIConnector(token_config)
        connection = connector.connect()
        
        responses.add(
            responses.GET,
            "https://api.example.com/data",
            json={"data": {"nested": "value"}},
            status=200
        )
        
        raw_content = connector.extract_content(connection)
        
        assert raw_content.metadata["extraction_rules_applied"] == 1
    
    @responses.activate
    def test_extract_content_failure(self, token_config):
        """Test extraction failure handling."""
        responses.add(
            responses.GET,
            "https://api.example.com/data",
            json={"status": "ok"},
            status=200
        )
        
        connector = APIConnector(token_config)
        connection = connector.connect()
        
        responses.add(
            responses.GET,
            "https://api.example.com/data",
            json={"error": "Not found"},
            status=404
        )
        
        with pytest.raises(ExtractionError) as exc_info:
            connector.extract_content(connection)
        
        assert "Failed to extract content" in str(exc_info.value)


class TestConnection:
    """Test Connection class."""
    
    def test_connection_initialization(self):
        """Test Connection initialization."""
        import requests
        session = requests.Session()
        connection = Connection(session, "https://api.example.com")
        
        assert connection.session == session
        assert connection.base_url == "https://api.example.com"
        assert isinstance(connection.connected_at, datetime)
    
    @responses.activate
    def test_connection_get(self):
        """Test Connection GET method."""
        responses.add(
            responses.GET,
            "https://api.example.com/endpoint",
            json={"result": "success"},
            status=200
        )
        
        import requests
        session = requests.Session()
        connection = Connection(session, "https://api.example.com")
        
        response = connection.get("/endpoint")
        
        assert response.status_code == 200
        assert response.json() == {"result": "success"}
    
    @responses.activate
    def test_connection_post(self):
        """Test Connection POST method."""
        responses.add(
            responses.POST,
            "https://api.example.com/endpoint",
            json={"result": "created"},
            status=201
        )
        
        import requests
        session = requests.Session()
        connection = Connection(session, "https://api.example.com")
        
        response = connection.post("/endpoint", json={"data": "test"})
        
        assert response.status_code == 201
        assert response.json() == {"result": "created"}
