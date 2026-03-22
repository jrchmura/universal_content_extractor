"""Unit tests for ExtractionEngine."""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
from src.engines import ExtractionEngine
from src.connectors import APIConnector, BrowserSessionConnector
from src.connectors.exceptions import ExtractionError
from src.models import ConnectorConfig, ConnectorMode, AuthMethod, BrowserType, DestinationType, RawContent


@pytest.fixture
def api_connector():
    """Mock API connector."""
    connector = Mock(spec=APIConnector)
    return connector


@pytest.fixture
def browser_connector():
    """Mock Browser Session connector."""
    connector = Mock(spec=BrowserSessionConnector)
    return connector


@pytest.fixture
def sample_raw_content():
    """Sample RawContent object."""
    return RawContent(
        content=b"Sample extracted content",
        source_url="https://example.com/data",
        extraction_timestamp=datetime.now(),
        metadata={"content_type": "application/json"}
    )


class TestExtractionEngineInitialization:
    """Test ExtractionEngine initialization."""
    
    def test_init_with_api_connector(self, api_connector):
        """Test initialization with API connector."""
        engine = ExtractionEngine(api_connector)
        
        assert engine.connector == api_connector
    
    def test_init_with_browser_connector(self, browser_connector):
        """Test initialization with browser connector."""
        engine = ExtractionEngine(browser_connector)
        
        assert engine.connector == browser_connector


class TestAPIExtraction:
    """Test extraction with API connector."""
    
    def test_extract_with_api_connector(self, api_connector, sample_raw_content):
        """Test successful extraction with API connector."""
        # Mock connection and extraction
        mock_connection = Mock()
        api_connector.connect.return_value = mock_connection
        api_connector.extract_content.return_value = sample_raw_content
        
        engine = ExtractionEngine(api_connector)
        result = engine.extract()
        
        # Verify connector methods were called
        api_connector.connect.assert_called_once()
        api_connector.extract_content.assert_called_once_with(mock_connection)
        
        # Verify result
        assert result == sample_raw_content
        assert result.content == b"Sample extracted content"
    
    def test_extract_api_connection_failure(self, api_connector):
        """Test extraction failure during API connection."""
        from src.connectors.exceptions import ConnectionError
        api_connector.connect.side_effect = ConnectionError("Connection failed")
        
        engine = ExtractionEngine(api_connector)
        
        with pytest.raises(ExtractionError) as exc_info:
            engine.extract()
        
        assert "Extraction failed" in str(exc_info.value)
    
    def test_extract_api_extraction_failure(self, api_connector):
        """Test extraction failure during content extraction."""
        mock_connection = Mock()
        api_connector.connect.return_value = mock_connection
        api_connector.extract_content.side_effect = ExtractionError("Extraction failed")
        
        engine = ExtractionEngine(api_connector)
        
        with pytest.raises(ExtractionError) as exc_info:
            engine.extract()
        
        assert "Extraction failed" in str(exc_info.value)


class TestBrowserExtraction:
    """Test extraction with Browser Session connector."""
    
    @patch('asyncio.run')
    def test_extract_with_browser_connector(self, mock_asyncio_run, browser_connector, sample_raw_content):
        """Test successful extraction with browser connector."""
        # Mock async operations
        mock_context = Mock()
        mock_asyncio_run.side_effect = [
            mock_context,  # attach_to_browser
            sample_raw_content,  # extract_rendered_content
            None  # disconnect
        ]
        
        engine = ExtractionEngine(browser_connector)
        result = engine.extract()
        
        # Verify result
        assert result == sample_raw_content
        assert result.content == b"Sample extracted content"
    
    @patch('asyncio.run')
    def test_extract_browser_attachment_failure(self, mock_asyncio_run, browser_connector):
        """Test extraction failure during browser attachment."""
        from src.connectors.exceptions import BrowserConnectionError
        mock_asyncio_run.side_effect = BrowserConnectionError("CDP connection failed")
        
        engine = ExtractionEngine(browser_connector)
        
        with pytest.raises(ExtractionError) as exc_info:
            engine.extract()
        
        assert "Extraction failed" in str(exc_info.value)
    
    @patch('asyncio.run')
    def test_extract_browser_extraction_failure(self, mock_asyncio_run, browser_connector):
        """Test extraction failure during content extraction."""
        mock_context = Mock()
        mock_asyncio_run.side_effect = [
            mock_context,  # attach_to_browser
            ExtractionError("Content extraction failed"),  # extract_rendered_content
        ]
        
        engine = ExtractionEngine(browser_connector)
        
        with pytest.raises(ExtractionError) as exc_info:
            engine.extract()
        
        # ExtractionError is re-raised directly
        assert "Content extraction failed" in str(exc_info.value)


class TestExtractionRules:
    """Test extraction rules application."""
    
    def test_apply_extraction_rules(self, api_connector, sample_raw_content):
        """Test extraction rules application."""
        engine = ExtractionEngine(api_connector)
        
        result = engine.apply_extraction_rules(sample_raw_content)
        
        # Rules are already applied by connectors, so result should be unchanged
        assert result == sample_raw_content
        assert result.content == b"Sample extracted content"


class TestConnectorModeSwitch:
    """Test switching between connector modes."""
    
    def test_unsupported_connector_type(self):
        """Test extraction with unsupported connector type."""
        unsupported_connector = Mock()
        
        engine = ExtractionEngine(unsupported_connector)
        
        with pytest.raises(ExtractionError) as exc_info:
            engine.extract()
        
        assert "Unsupported connector type" in str(exc_info.value)


class TestRawContentOutput:
    """Test raw content output format."""
    
    def test_raw_content_format(self, api_connector, sample_raw_content):
        """Test that extraction returns RawContent object."""
        mock_connection = Mock()
        api_connector.connect.return_value = mock_connection
        api_connector.extract_content.return_value = sample_raw_content
        
        engine = ExtractionEngine(api_connector)
        result = engine.extract()
        
        # Verify RawContent format
        assert isinstance(result, RawContent)
        assert hasattr(result, 'content')
        assert hasattr(result, 'source_url')
        assert hasattr(result, 'extraction_timestamp')
        assert hasattr(result, 'metadata')
        assert isinstance(result.content, bytes)
