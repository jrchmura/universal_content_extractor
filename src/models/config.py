"""Configuration data models."""

from dataclasses import dataclass, field
from typing import Optional, List, Dict, Any
from .enums import (
    ConnectorMode,
    AuthMethod,
    BrowserType,
    RefreshCadence,
    DestinationType,
    WriteMode,
)


@dataclass
class ConnectorConfig:
    """YAML connector configuration."""
    
    # Required fields
    source_name: str
    connector_mode: ConnectorMode
    target_url: str
    auth_method: AuthMethod
    extraction_rules: List[Dict[str, Any]]
    tenant_id: str
    layer_target: int  # 1, 2, or 3
    output_destination: DestinationType
    output_path: str
    
    # Optional fields
    write_mode: WriteMode = WriteMode.OVERWRITE  # Default: OVERWRITE
    refresh_cadence: RefreshCadence = RefreshCadence.DAILY
    api_token: Optional[str] = None
    oauth_config: Optional[Dict[str, Any]] = None
    browser: Optional[BrowserType] = None
    cdp_port: int = 9222  # CDP debugging port for browser_session mode
    output_credentials: Optional[str] = None
    
    # Crawl mode fields (for browser_session deep crawl)
    crawl_mode: str = "single"  # Options: single, deep
    max_depth: int = 1  # Maximum crawl depth (1-3)
    stay_on_domain: bool = True  # Only crawl same domain
    url_pattern_filter: Optional[str] = None  # Regex filter for URLs
    extract_links_by_type: str = "all"  # Options: organic_results, all, pattern
    max_pages: int = 10  # Maximum total pages to crawl (default: 10)
    concurrent_crawl: bool = False  # Enable concurrent page extraction
    max_concurrent: int = 3  # Maximum concurrent crawl workers (default: 3)
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        # Validate layer_target
        if self.layer_target not in [1, 2, 3]:
            raise ValueError(f"layer_target must be 1, 2, or 3, got {self.layer_target}")
        
        # Validate crawl_mode
        if self.crawl_mode not in ["single", "deep"]:
            raise ValueError(f"crawl_mode must be 'single' or 'deep', got {self.crawl_mode}")
        
        # Validate max_depth
        if not 1 <= self.max_depth <= 3:
            raise ValueError(f"max_depth must be between 1 and 3, got {self.max_depth}")
        
        # Validate extract_links_by_type
        if self.extract_links_by_type not in ["organic_results", "all", "pattern"]:
            raise ValueError(f"extract_links_by_type must be 'organic_results', 'all', or 'pattern', got {self.extract_links_by_type}")
        
        # Validate max_pages
        if self.max_pages < 1:
            raise ValueError(f"max_pages must be at least 1, got {self.max_pages}")
        
        # Validate max_concurrent
        if self.max_concurrent < 1:
            raise ValueError(f"max_concurrent must be at least 1, got {self.max_concurrent}")
        
        # Validate conditional fields
        if self.auth_method == AuthMethod.TOKEN and not self.api_token:
            raise ValueError("api_token is required when auth_method is 'token'")
        
        if self.auth_method == AuthMethod.OAUTH and not self.oauth_config:
            raise ValueError("oauth_config is required when auth_method is 'oauth'")
        
        if self.connector_mode == ConnectorMode.BROWSER_SESSION and not self.browser:
            raise ValueError("browser field is required when connector_mode is 'browser_session'")
        
        # S3 and LOCAL_FILESYSTEM do not require credentials
        if self.output_destination not in [DestinationType.S3, DestinationType.LOCAL_FILESYSTEM] and not self.output_credentials:
            raise ValueError(f"output_credentials is required for output_destination '{self.output_destination.value}'")


@dataclass
class OutputDestinationConfig:
    """Output destination configuration."""
    
    destination_type: DestinationType
    output_path: str
    write_mode: WriteMode
    tenant_id: str
    credentials_ref: Optional[str] = None
    
    def __post_init__(self):
        """Validate configuration after initialization."""
        # S3 and LOCAL_FILESYSTEM do not require credentials
        if self.destination_type not in [DestinationType.S3, DestinationType.LOCAL_FILESYSTEM] and not self.credentials_ref:
            raise ValueError(f"credentials_ref is required for destination_type '{self.destination_type.value}'")
