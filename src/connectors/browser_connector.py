"""Browser Session Connector for CDP-attached browser automation."""

from playwright.async_api import async_playwright, Browser, BrowserContext, Page
from typing import Optional, List, Set
from datetime import datetime
from urllib.parse import urljoin, urlparse
import hashlib
import re
import html2text
import asyncio
from src.models import ConnectorConfig, BrowserType, RawContent, MarkdownBrain
from .exceptions import BrowserConnectionError, ConfigurationError, ExtractionError


class BrowserSessionConnector:
    """
    Attaches to existing authenticated Chrome or Firefox browser profiles via CDP/WebSocket.
    
    Patent alignment: Browser session mode MUST use CDP/WebSocket attachment to existing 
    Chrome or Firefox profiles — not new browser launches with hardcoded credentials.
    """
    
    def __init__(self, config: ConnectorConfig):
        """
        Initialize browser session connector with configuration.
        
        Args:
            config: ConnectorConfig with browser_session mode settings
        """
        self.config = config
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.cdp_bridge = None
        
        # Validate browser field is present
        if not self.config.browser:
            raise ConfigurationError("browser field is required for browser_session mode")
    
    async def attach_to_browser(self) -> BrowserContext:
        """
        Attach to existing authenticated browser session via CDP.
        
        CRITICAL: Uses connect_over_cdp() to attach to existing browser,
        NEVER launches a new browser instance.
        
        Returns:
            BrowserContext object connected to existing browser profile
            
        Raises:
            BrowserConnectionError: If CDP connection fails
            ConfigurationError: If browser field is missing or invalid
        """
        try:
            # Initialize Playwright
            self.playwright = await async_playwright().start()
            
            # Build CDP endpoint URL
            cdp_endpoint = f"http://localhost:{self.config.cdp_port}"
            
            # Attach to existing browser via CDP based on browser type
            if self.config.browser == BrowserType.CHROME:
                # CRITICAL: Use connect_over_cdp() NOT launch()
                self.browser = await self.playwright.chromium.connect_over_cdp(cdp_endpoint)
            elif self.config.browser == BrowserType.FIREFOX:
                # CRITICAL: Use connect_over_cdp() NOT launch()
                self.browser = await self.playwright.firefox.connect_over_cdp(cdp_endpoint)
            else:
                raise ConfigurationError(f"Unsupported browser type: {self.config.browser}")
            
            # Get the default context (existing browser session)
            # This reuses the authenticated session from the user's browser
            contexts = self.browser.contexts
            if contexts:
                self.context = contexts[0]
            else:
                # Create new context if none exists
                self.context = await self.browser.new_context()
            
            return self.context
            
        except Exception as e:
            if isinstance(e, (BrowserConnectionError, ConfigurationError)):
                raise
            raise BrowserConnectionError(f"Failed to attach to browser via CDP: {e}")
    
    async def extract_rendered_content(self, context: BrowserContext) -> RawContent:
        """
        Extract fully rendered DOM content including JavaScript-generated elements.
        
        CRITICAL: Calls wait_for_javascript_completion() BEFORE page.content()
        to ensure full JavaScript-rendered DOM is captured.
        
        Args:
            context: Browser context attached to authenticated session
            
        Returns:
            RawContent object containing rendered DOM content
            
        Raises:
            ExtractionError: If extraction fails
        """
        try:
            # Create new page in the context
            page = await context.new_page()
            
            try:
                # Navigate to target URL
                await page.goto(self.config.target_url, wait_until="domcontentloaded")
                
                # CRITICAL: Wait for JavaScript completion BEFORE extracting content
                await self.wait_for_javascript_completion(page)
                
                # Get rendered DOM content
                raw_html = await page.content()
                
                # Apply extraction rules if configured (placeholder for now)
                # In a full implementation, this would parse raw_html with extraction rules
                
                # Create RawContent object
                return RawContent(
                    content=raw_html.encode('utf-8'),
                    source_url=self.config.target_url,
                    extraction_timestamp=datetime.now(),
                    metadata={
                        "browser": self.config.browser.value,
                        "cdp_port": self.config.cdp_port,
                        "javascript_rendered": True,
                        "extraction_rules_applied": len(self.config.extraction_rules),
                    }
                )
                
            finally:
                # Close the page
                await page.close()
                
        except Exception as e:
            if isinstance(e, ExtractionError):
                raise
            raise ExtractionError(f"Failed to extract rendered content: {e}")
    
    async def wait_for_javascript_completion(self, page: Page, timeout_ms: int = 30000) -> None:
        """
        Wait for JavaScript execution to complete before extraction.
        
        Uses "networkidle" state to ensure all JavaScript has finished executing
        and dynamic content has been loaded.
        
        Args:
            page: Browser page object
            timeout_ms: Maximum wait time in milliseconds (default: 30000)
            
        Raises:
            ExtractionError: If timeout is exceeded
        """
        try:
            # Wait for network to be idle (no more than 2 network connections for at least 500ms)
            await page.wait_for_load_state("networkidle", timeout=timeout_ms)
        except Exception as e:
            raise ExtractionError(f"Timeout waiting for JavaScript completion: {e}")
    
    async def _apply_extraction_rules(self, page: Page) -> bytes:
        """
        Apply extraction rules to the fully rendered DOM.
        
        Args:
            page: Browser page with rendered content
            
        Returns:
            Extracted content as bytes
        """
        # For now, return full page content
        # In a full implementation, this would apply CSS selectors, XPath queries, etc.
        # based on extraction_rules from config
        
        # Example extraction rule processing:
        # - CSS selectors: page.query_selector()
        # - XPath queries: page.query_selector()
        # - JavaScript evaluation: page.evaluate()
        # - Element text extraction
        # - Attribute extraction
        
        content = await page.content()
        return content.encode('utf-8')
    
    async def disconnect(self) -> None:
        """
        Disconnect from browser session.
        
        CRITICAL: Closes the Playwright context only, NEVER calls browser.close()
        to leave the user's browser running with their authenticated session intact.
        """
        try:
            if self.context:
                # CRITICAL: Close context only, DO NOT close browser
                await self.context.close()
                self.context = None
            
            # DO NOT call browser.close() - this would terminate the user's browser
            # The browser remains running with the user's authenticated session
            
            if self.playwright:
                await self.playwright.stop()
                self.playwright = None
                
        except Exception as e:
            # Log error but don't raise - disconnection is best-effort
            pass
    
    async def capture_page_as_markdown(self, url: str) -> MarkdownBrain:
        """
        CAPABILITY 1: Universal Page Capture - Convert any URL to clean Markdown.
        
        Navigates to URL using existing CDP-attached browser session, waits for
        JavaScript completion, extracts full rendered DOM, converts HTML to Markdown,
        and strips ads/nav/footers.
        
        Args:
            url: Target URL to capture
            
        Returns:
            MarkdownBrain object with clean markdown content
            
        Raises:
            ExtractionError: If capture fails
        """
        try:
            # Ensure we have an active context
            if not self.context:
                await self.attach_to_browser()
            
            # Create new page in the context
            page = await self.context.new_page()
            
            try:
                # Navigate to target URL
                await page.goto(url, wait_until="domcontentloaded")
                
                # Wait for JavaScript completion
                await self.wait_for_javascript_completion(page)
                
                # Get rendered DOM content
                raw_html = await page.content()
                
                # Strip ads, nav bars, footers via CSS selector exclusion
                cleaned_html = await self._strip_unwanted_elements(page)
                
                # Convert HTML to clean Markdown
                markdown_content = self._html_to_markdown(cleaned_html)
                
                # Calculate content hash
                content_hash = hashlib.sha256(markdown_content.encode('utf-8')).hexdigest()
                
                # Create MarkdownBrain object
                return MarkdownBrain(
                    content=markdown_content,
                    source_url=url,
                    extraction_timestamp=datetime.now(),
                    content_hash=content_hash,
                    metadata={
                        "browser": self.config.browser.value if self.config.browser else "unknown",
                        "cdp_port": self.config.cdp_port,
                        "javascript_rendered": True,
                        "capture_mode": "single",
                    }
                )
                
            finally:
                # Close the page
                await page.close()
                
        except Exception as e:
            if isinstance(e, ExtractionError):
                raise
            raise ExtractionError(f"Failed to capture page as markdown: {e}")
    
    async def crawl(self, start_url: str, depth: int) -> List[MarkdownBrain]:
        """
        CAPABILITY 2: Deep Crawl Mode - Recursively follow links and capture pages.
        
        Extracts current page as markdown, finds all links, filters by domain/pattern,
        and recursively crawls up to max_depth. Deduplicates URLs already visited.
        Supports concurrent crawling for faster extraction.
        
        Args:
            start_url: Starting URL for crawl
            depth: Current depth level (starts at 0)
            
        Returns:
            List of MarkdownBrain objects, one per page
            
        Raises:
            ExtractionError: If crawl fails
        """
        try:
            # Track visited URLs to avoid duplicates
            visited_urls: Set[str] = set()
            results: List[MarkdownBrain] = []
            
            # Perform crawl (concurrent or sequential based on config)
            if self.config.concurrent_crawl:
                await self._crawl_concurrent(start_url, depth, visited_urls, results)
            else:
                await self._crawl_recursive(start_url, depth, visited_urls, results)
            
            return results
            
        except Exception as e:
            if isinstance(e, ExtractionError):
                raise
            raise ExtractionError(f"Failed to crawl pages: {e}")
    
    async def _crawl_concurrent(
        self,
        start_url: str,
        current_depth: int,
        visited_urls: Set[str],
        results: List[MarkdownBrain]
    ) -> None:
        """
        Concurrent crawl implementation for faster extraction.
        
        Args:
            start_url: Starting URL to crawl
            current_depth: Current depth level
            visited_urls: Set of already visited URLs
            results: List to accumulate MarkdownBrain results
        """
        # Create a semaphore to limit concurrent workers
        semaphore = asyncio.Semaphore(self.config.max_concurrent)
        
        async def crawl_with_semaphore(url: str, depth: int):
            async with semaphore:
                await self._crawl_recursive(url, depth, visited_urls, results)
        
        # Start with the initial URL
        await crawl_with_semaphore(start_url, current_depth)
    
    async def _crawl_recursive(
        self,
        url: str,
        current_depth: int,
        visited_urls: Set[str],
        results: List[MarkdownBrain]
    ) -> None:
        """
        Recursive helper for deep crawl.
        
        Args:
            url: Current URL to crawl
            current_depth: Current depth level
            visited_urls: Set of already visited URLs
            results: List to accumulate MarkdownBrain results
        """
        # Check if we've reached max_pages limit
        if len(results) >= self.config.max_pages:
            return
        
        # Check if already visited (deduplicate by URL hash)
        url_hash = hashlib.sha256(url.encode('utf-8')).hexdigest()
        if url_hash in visited_urls:
            return
        
        # Mark as visited
        visited_urls.add(url_hash)
        
        # Capture current page as markdown
        try:
            brain = await self.capture_page_as_markdown(url)
            brain.metadata["crawl_depth"] = current_depth
            results.append(brain)
        except Exception as e:
            # Log error but continue crawling other pages
            print(f"Failed to capture {url}: {e}")
            return
        
        # Stop if we've reached max depth or max pages
        if current_depth >= self.config.max_depth or len(results) >= self.config.max_pages:
            return
        
        # Ensure we have an active context
        if not self.context:
            await self.attach_to_browser()
        
        # Extract links from current page
        page = await self.context.new_page()
        try:
            await page.goto(url, wait_until="domcontentloaded")
            await self.wait_for_javascript_completion(page)
            
            # Find links based on extract_links_by_type
            links = await self._extract_links_by_type(page, url)
            
            # Filter links based on config
            filtered_links = self._filter_links(url, links)
            
            # Limit to remaining pages
            remaining_pages = self.config.max_pages - len(results)
            filtered_links = filtered_links[:remaining_pages]
            
            # Recursively crawl each link (concurrent or sequential)
            if self.config.concurrent_crawl:
                # Create tasks for concurrent crawling
                tasks = []
                semaphore = asyncio.Semaphore(self.config.max_concurrent)
                
                async def crawl_with_semaphore(link: str):
                    async with semaphore:
                        await self._crawl_recursive(link, current_depth + 1, visited_urls, results)
                
                for link in filtered_links:
                    if len(results) < self.config.max_pages:
                        tasks.append(crawl_with_semaphore(link))
                
                # Wait for all tasks to complete
                if tasks:
                    await asyncio.gather(*tasks, return_exceptions=True)
            else:
                # Sequential crawling
                for link in filtered_links:
                    if len(results) >= self.config.max_pages:
                        break
                    await self._crawl_recursive(link, current_depth + 1, visited_urls, results)
                
        finally:
            await page.close()
    
    async def _extract_links_by_type(self, page: Page, base_url: str) -> List[str]:
        """
        Extract links from page based on extract_links_by_type config.
        
        Args:
            page: Browser page with rendered content
            base_url: Base URL for context
            
        Returns:
            List of extracted URLs
        """
        if self.config.extract_links_by_type == "organic_results":
            # Extract only organic search result links (skip ads, nav, Google internal links)
            # Selector for Google organic results: div#search a[href]:not([href*="google.com"])
            links = await page.evaluate("""
                () => {
                    const anchors = Array.from(document.querySelectorAll('div#search a[href]:not([href*="google.com"])'));
                    return anchors.map(a => a.href).filter(href => href && href.startsWith('http'));
                }
            """)
        elif self.config.extract_links_by_type == "pattern":
            # Extract links matching url_pattern_filter
            all_links = await page.evaluate("""
                () => {
                    const anchors = Array.from(document.querySelectorAll('a[href]'));
                    return anchors.map(a => a.href).filter(href => href && href.startsWith('http'));
                }
            """)
            # Filter by pattern (done in _filter_links)
            links = all_links
        else:  # "all"
            # Extract all links
            links = await page.evaluate("""
                () => {
                    const anchors = Array.from(document.querySelectorAll('a[href]'));
                    return anchors.map(a => a.href).filter(href => href && href.startsWith('http'));
                }
            """)
        
        return links
    
    def _filter_links(self, base_url: str, links: List[str]) -> List[str]:
        """
        Filter links based on stay_on_domain and url_pattern_filter config.
        
        Args:
            base_url: Base URL for domain comparison
            links: List of URLs to filter
            
        Returns:
            Filtered list of URLs
        """
        filtered = []
        base_domain = urlparse(base_url).netloc
        
        for link in links:
            # Skip empty or invalid links
            if not link or not link.startswith('http'):
                continue
            
            # Apply stay_on_domain filter
            if self.config.stay_on_domain:
                link_domain = urlparse(link).netloc
                if link_domain != base_domain:
                    continue
            
            # Apply url_pattern_filter if configured
            if self.config.url_pattern_filter:
                try:
                    if not re.search(self.config.url_pattern_filter, link):
                        continue
                except re.error:
                    # Invalid regex - skip filter
                    pass
            
            filtered.append(link)
        
        return filtered
    
    async def _strip_unwanted_elements(self, page: Page) -> str:
        """
        Strip ads, nav bars, footers, and other unwanted elements from page.
        
        Args:
            page: Browser page with rendered content
            
        Returns:
            Cleaned HTML content
        """
        # CSS selectors for common unwanted elements
        unwanted_selectors = [
            'nav', 'header', 'footer',
            '.advertisement', '.ad', '.ads',
            '.sidebar', '.menu', '.navigation',
            '.cookie-banner', '.popup', '.modal',
            '[role="banner"]', '[role="navigation"]',
            '#header', '#footer', '#sidebar', '#nav',
        ]
        
        # Remove unwanted elements
        for selector in unwanted_selectors:
            try:
                await page.evaluate(f"""
                    () => {{
                        const elements = document.querySelectorAll('{selector}');
                        elements.forEach(el => el.remove());
                    }}
                """)
            except:
                # Ignore errors for invalid selectors
                pass
        
        # Get cleaned HTML
        cleaned_html = await page.content()
        return cleaned_html
    
    def _html_to_markdown(self, html: str) -> str:
        """
        Convert HTML to clean Markdown using html2text.
        
        Args:
            html: HTML content to convert
            
        Returns:
            Markdown formatted content
        """
        # Initialize html2text converter
        h = html2text.HTML2Text()
        
        # Configure converter
        h.ignore_links = False
        h.ignore_images = False
        h.ignore_emphasis = False
        h.body_width = 0  # Don't wrap lines
        h.unicode_snob = True  # Use unicode characters
        h.skip_internal_links = True
        
        # Convert HTML to Markdown
        markdown = h.handle(html)
        
        return markdown.strip()
