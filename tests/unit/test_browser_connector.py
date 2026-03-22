"""Unit tests for BrowserSessionConnector."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from datetime import datetime
from src.connectors import BrowserSessionConnector, BrowserConnectionError, ConfigurationError, ExtractionError
from src.models import ConnectorConfig, ConnectorMode, AuthMethod, BrowserType, DestinationType


@pytest.fixture
def chrome_config():
    """Configuration for Chrome browser session."""
    return ConnectorConfig(
        source_name="test-chrome-source",
        connector_mode=ConnectorMode.BROWSER_SESSION,
        target_url="https://internal-wiki.company.com",
        auth_method=AuthMethod.BROWSER_AUTH,
        browser=BrowserType.CHROME,
        cdp_port=9222,
        extraction_rules=[{"selector": ".content", "type": "css"}],
        tenant_id="550e8400-e29b-41d4-a716-446655440000",
        layer_target=1,
        output_destination=DestinationType.GOOGLE_DRIVE,
        output_path="Brains/L1/",
        output_credentials="google-oauth-creds",
    )


@pytest.fixture
def firefox_config():
    """Configuration for Firefox browser session."""
    return ConnectorConfig(
        source_name="test-firefox-source",
        connector_mode=ConnectorMode.BROWSER_SESSION,
        target_url="https://internal-wiki.company.com",
        auth_method=AuthMethod.BROWSER_AUTH,
        browser=BrowserType.FIREFOX,
        cdp_port=9222,
        extraction_rules=[{"selector": ".content", "type": "css"}],
        tenant_id="550e8400-e29b-41d4-a716-446655440000",
        layer_target=1,
        output_destination=DestinationType.GOOGLE_DRIVE,
        output_path="Brains/L1/",
        output_credentials="google-oauth-creds",
    )


class TestBrowserSessionConnectorInitialization:
    """Test BrowserSessionConnector initialization."""
    
    def test_init_with_chrome(self, chrome_config):
        """Test initialization with Chrome browser."""
        connector = BrowserSessionConnector(chrome_config)
        
        assert connector.config == chrome_config
        assert connector.playwright is None
        assert connector.browser is None
        assert connector.context is None
    
    def test_init_with_firefox(self, firefox_config):
        """Test initialization with Firefox browser."""
        connector = BrowserSessionConnector(firefox_config)
        
        assert connector.config == firefox_config
        assert connector.playwright is None
    
    def test_init_without_browser_field(self, chrome_config):
        """Test initialization fails without browser field."""
        chrome_config.browser = None
        
        with pytest.raises(ConfigurationError) as exc_info:
            BrowserSessionConnector(chrome_config)
        
        assert "browser field is required" in str(exc_info.value)


class TestCDPAttachment:
    """Test CDP browser attachment."""
    
    @pytest.mark.asyncio
    async def test_attach_to_chrome_via_cdp(self, chrome_config):
        """Test attaching to Chrome browser via CDP (connect_over_cdp)."""
        connector = BrowserSessionConnector(chrome_config)
        
        # Mock Playwright and browser
        mock_playwright = AsyncMock()
        mock_browser = AsyncMock()
        mock_context = AsyncMock()
        mock_browser.contexts = [mock_context]
        
        with patch('src.connectors.browser_connector.async_playwright') as mock_async_pw:
            mock_async_pw.return_value.start = AsyncMock(return_value=mock_playwright)
            mock_playwright.chromium.connect_over_cdp = AsyncMock(return_value=mock_browser)
            
            context = await connector.attach_to_browser()
            
            # Verify connect_over_cdp was called (NOT launch)
            mock_playwright.chromium.connect_over_cdp.assert_called_once_with("http://localhost:9222")
            assert context == mock_context
    
    @pytest.mark.asyncio
    async def test_attach_to_firefox_via_cdp(self, firefox_config):
        """Test attaching to Firefox browser via CDP (connect_over_cdp)."""
        connector = BrowserSessionConnector(firefox_config)
        
        # Mock Playwright and browser
        mock_playwright = AsyncMock()
        mock_browser = AsyncMock()
        mock_context = AsyncMock()
        mock_browser.contexts = [mock_context]
        
        with patch('src.connectors.browser_connector.async_playwright') as mock_async_pw:
            mock_async_pw.return_value.start = AsyncMock(return_value=mock_playwright)
            mock_playwright.firefox.connect_over_cdp = AsyncMock(return_value=mock_browser)
            
            context = await connector.attach_to_browser()
            
            # Verify connect_over_cdp was called (NOT launch)
            mock_playwright.firefox.connect_over_cdp.assert_called_once_with("http://localhost:9222")
            assert context == mock_context
    
    @pytest.mark.asyncio
    async def test_custom_cdp_port(self, chrome_config):
        """Test custom CDP port configuration."""
        chrome_config.cdp_port = 9333
        connector = BrowserSessionConnector(chrome_config)
        
        mock_playwright = AsyncMock()
        mock_browser = AsyncMock()
        mock_context = AsyncMock()
        mock_browser.contexts = [mock_context]
        
        with patch('src.connectors.browser_connector.async_playwright') as mock_async_pw:
            mock_async_pw.return_value.start = AsyncMock(return_value=mock_playwright)
            mock_playwright.chromium.connect_over_cdp = AsyncMock(return_value=mock_browser)
            
            await connector.attach_to_browser()
            
            # Verify custom port was used
            mock_playwright.chromium.connect_over_cdp.assert_called_once_with("http://localhost:9333")
    
    @pytest.mark.asyncio
    async def test_cdp_connection_failure(self, chrome_config):
        """Test CDP connection failure handling."""
        connector = BrowserSessionConnector(chrome_config)
        
        mock_playwright = AsyncMock()
        
        with patch('src.connectors.browser_connector.async_playwright') as mock_async_pw:
            mock_async_pw.return_value.start = AsyncMock(return_value=mock_playwright)
            mock_playwright.chromium.connect_over_cdp = AsyncMock(side_effect=Exception("Connection refused"))
            
            with pytest.raises(BrowserConnectionError) as exc_info:
                await connector.attach_to_browser()
            
            assert "Failed to attach to browser via CDP" in str(exc_info.value)


class TestJavaScriptRenderedContentExtraction:
    """Test JavaScript-rendered content extraction."""
    
    @pytest.mark.asyncio
    async def test_extract_rendered_content_waits_for_javascript(self, chrome_config):
        """Test that extract_rendered_content waits for JavaScript completion."""
        connector = BrowserSessionConnector(chrome_config)
        
        # Mock context and page
        mock_context = AsyncMock()
        mock_page = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)
        mock_page.goto = AsyncMock()
        mock_page.wait_for_load_state = AsyncMock()  # This is the critical wait
        mock_page.content = AsyncMock(return_value="<html><body>Rendered content</body></html>")
        mock_page.close = AsyncMock()
        
        raw_content = await connector.extract_rendered_content(mock_context)
        
        # Verify JavaScript completion was awaited BEFORE content extraction
        mock_page.wait_for_load_state.assert_called_once_with("networkidle", timeout=30000)
        mock_page.content.assert_called_once()
        
        # Verify wait was called before content
        assert mock_page.wait_for_load_state.call_count == 1
        assert raw_content.metadata["javascript_rendered"] is True
    
    @pytest.mark.asyncio
    async def test_wait_for_javascript_completion(self, chrome_config):
        """Test wait_for_javascript_completion method."""
        connector = BrowserSessionConnector(chrome_config)
        
        mock_page = AsyncMock()
        mock_page.wait_for_load_state = AsyncMock()
        
        await connector.wait_for_javascript_completion(mock_page)
        
        # Verify networkidle state was used
        mock_page.wait_for_load_state.assert_called_once_with("networkidle", timeout=30000)
    
    @pytest.mark.asyncio
    async def test_wait_for_javascript_timeout(self, chrome_config):
        """Test JavaScript completion timeout handling."""
        connector = BrowserSessionConnector(chrome_config)
        
        mock_page = AsyncMock()
        mock_page.wait_for_load_state = AsyncMock(side_effect=Exception("Timeout"))
        
        with pytest.raises(ExtractionError) as exc_info:
            await connector.wait_for_javascript_completion(mock_page)
        
        assert "Timeout waiting for JavaScript completion" in str(exc_info.value)
    
    @pytest.mark.asyncio
    async def test_extract_full_rendered_dom(self, chrome_config):
        """Test extraction of full rendered DOM including JavaScript-generated content."""
        connector = BrowserSessionConnector(chrome_config)
        
        mock_context = AsyncMock()
        mock_page = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)
        mock_page.goto = AsyncMock()
        mock_page.wait_for_load_state = AsyncMock()
        
        # Simulate JavaScript-rendered content
        rendered_html = "<html><body><div class='dynamic'>JS-generated content</div></body></html>"
        mock_page.content = AsyncMock(return_value=rendered_html)
        mock_page.close = AsyncMock()
        
        raw_content = await connector.extract_rendered_content(mock_context)
        
        assert b"JS-generated content" in raw_content.content
        assert raw_content.source_url == chrome_config.target_url
        assert isinstance(raw_content.extraction_timestamp, datetime)


class TestDisconnect:
    """Test disconnect behavior."""
    
    @pytest.mark.asyncio
    async def test_disconnect_closes_context_only(self, chrome_config):
        """Test that disconnect closes context but NOT browser."""
        connector = BrowserSessionConnector(chrome_config)
        
        # Mock context and playwright
        mock_context = AsyncMock()
        mock_playwright = AsyncMock()
        mock_browser = AsyncMock()
        
        connector.context = mock_context
        connector.playwright = mock_playwright
        connector.browser = mock_browser
        
        await connector.disconnect()
        
        # Verify context.close() was called
        mock_context.close.assert_called_once()
        
        # CRITICAL: Verify browser.close() was NOT called
        mock_browser.close.assert_not_called()
        
        # Verify playwright was stopped
        mock_playwright.stop.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_disconnect_without_context(self, chrome_config):
        """Test disconnect when no context exists."""
        connector = BrowserSessionConnector(chrome_config)
        
        # No context set
        connector.context = None
        mock_playwright = AsyncMock()
        connector.playwright = mock_playwright
        
        # Should not raise
        await connector.disconnect()
        
        mock_playwright.stop.assert_called_once()


class TestBrowserSessionStateReuse:
    """Test browser session state reuse."""
    
    @pytest.mark.asyncio
    async def test_reuses_existing_browser_context(self, chrome_config):
        """Test that connector reuses existing browser context (authenticated session)."""
        connector = BrowserSessionConnector(chrome_config)
        
        # Mock existing context (user's authenticated session)
        mock_playwright = AsyncMock()
        mock_browser = AsyncMock()
        mock_existing_context = AsyncMock()
        mock_browser.contexts = [mock_existing_context]  # Existing context
        
        with patch('src.connectors.browser_connector.async_playwright') as mock_async_pw:
            mock_async_pw.return_value.start = AsyncMock(return_value=mock_playwright)
            mock_playwright.chromium.connect_over_cdp = AsyncMock(return_value=mock_browser)
            
            context = await connector.attach_to_browser()
            
            # Verify existing context was reused (not new_context called)
            assert context == mock_existing_context
            mock_browser.new_context.assert_not_called()


class TestExtractionRules:
    """Test extraction rules application."""
    
    @pytest.mark.asyncio
    async def test_extraction_rules_applied(self, chrome_config):
        """Test that extraction rules are applied to rendered content."""
        connector = BrowserSessionConnector(chrome_config)
        
        mock_context = AsyncMock()
        mock_page = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)
        mock_page.goto = AsyncMock()
        mock_page.wait_for_load_state = AsyncMock()
        mock_page.content = AsyncMock(return_value="<html><body>Content</body></html>")
        mock_page.close = AsyncMock()
        
        raw_content = await connector.extract_rendered_content(mock_context)
        
        assert raw_content.metadata["extraction_rules_applied"] == 1
    
    @pytest.mark.asyncio
    async def test_page_navigation_to_target_url(self, chrome_config):
        """Test that page navigates to configured target URL."""
        connector = BrowserSessionConnector(chrome_config)
        
        mock_context = AsyncMock()
        mock_page = AsyncMock()
        mock_context.new_page = AsyncMock(return_value=mock_page)
        mock_page.goto = AsyncMock()
        mock_page.wait_for_load_state = AsyncMock()
        mock_page.content = AsyncMock(return_value="<html></html>")
        mock_page.close = AsyncMock()
        
        await connector.extract_rendered_content(mock_context)
        
        # Verify navigation to target URL
        mock_page.goto.assert_called_once_with(
            chrome_config.target_url,
            wait_until="domcontentloaded"
        )
