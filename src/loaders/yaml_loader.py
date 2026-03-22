"""YAML configuration loader."""

import yaml
from pathlib import Path
from typing import Dict, Any
from src.models import (
    ConnectorConfig,
    ConnectorMode,
    AuthMethod,
    BrowserType,
    RefreshCadence,
    DestinationType,
    WriteMode,
)


class ConfigValidationError(Exception):
    """Raised when configuration validation fails."""
    pass


class YAMLConfigLoader:
    """Parses and validates YAML connector configuration files."""
    
    REQUIRED_FIELDS = {
        "source_name",
        "connector_mode",
        "target_url",
        "auth_method",
        "extraction_rules",
        "tenant_id",
        "layer_target",
        "output_destination",
        "output_path",
    }
    
    def load_config(self, config_path: str) -> ConnectorConfig:
        """
        Load and validate YAML connector configuration.
        
        Args:
            config_path: Path to YAML configuration file
            
        Returns:
            ConnectorConfig object with validated fields
            
        Raises:
            ConfigValidationError: If required fields are missing or invalid
        """
        try:
            path = Path(config_path)
            if not path.exists():
                raise ConfigValidationError(f"Configuration file not found: {config_path}")
            
            with open(path, 'r') as f:
                config_dict = yaml.safe_load(f)
            
            if not isinstance(config_dict, dict):
                raise ConfigValidationError("Configuration file must contain a YAML dictionary")
            
            # Validate configuration
            self.validate_config(config_dict)
            
            # Convert to ConnectorConfig
            return self._dict_to_config(config_dict)
            
        except yaml.YAMLError as e:
            raise ConfigValidationError(f"Failed to parse YAML file: {e}")
        except Exception as e:
            if isinstance(e, ConfigValidationError):
                raise
            raise ConfigValidationError(f"Failed to load configuration: {e}")
    
    def validate_config(self, config: Dict[str, Any]) -> bool:
        """
        Validate connector configuration against schema.
        
        Args:
            config: Dictionary representation of YAML config
            
        Returns:
            True if valid, raises exception otherwise
            
        Raises:
            ConfigValidationError: If validation fails
        """
        # Check required fields
        missing_fields = self.REQUIRED_FIELDS - set(config.keys())
        if missing_fields:
            raise ConfigValidationError(
                f"Missing required fields: {', '.join(sorted(missing_fields))}"
            )
        
        # Validate connector_mode
        try:
            connector_mode = ConnectorMode(config["connector_mode"])
        except ValueError:
            valid_modes = [mode.value for mode in ConnectorMode]
            raise ConfigValidationError(
                f"Invalid connector_mode '{config['connector_mode']}'. "
                f"Must be one of: {', '.join(valid_modes)}"
            )
        
        # Validate auth_method
        try:
            auth_method = AuthMethod(config["auth_method"])
        except ValueError:
            valid_methods = [method.value for method in AuthMethod]
            raise ConfigValidationError(
                f"Invalid auth_method '{config['auth_method']}'. "
                f"Must be one of: {', '.join(valid_methods)}"
            )
        
        # Validate output_destination
        try:
            DestinationType(config["output_destination"])
        except ValueError:
            valid_destinations = [dest.value for dest in DestinationType]
            raise ConfigValidationError(
                f"Invalid output_destination '{config['output_destination']}'. "
                f"Must be one of: {', '.join(valid_destinations)}"
            )
        
        # Validate layer_target
        layer_target = config["layer_target"]
        if not isinstance(layer_target, int) or layer_target not in [1, 2, 3]:
            raise ConfigValidationError(
                f"layer_target must be 1, 2, or 3, got {layer_target}"
            )
        
        # Validate extraction_rules
        if not isinstance(config["extraction_rules"], list):
            raise ConfigValidationError("extraction_rules must be a list")
        
        if not config["extraction_rules"]:
            raise ConfigValidationError("extraction_rules cannot be empty")
        
        # Validate conditional fields
        self._validate_conditional_fields(config, connector_mode, auth_method)
        
        return True
    
    def _validate_conditional_fields(
        self,
        config: Dict[str, Any],
        connector_mode: ConnectorMode,
        auth_method: AuthMethod
    ) -> None:
        """Validate conditional fields based on mode and auth method."""
        
        # Validate auth_method conditional fields
        if auth_method == AuthMethod.TOKEN:
            if "api_token" not in config or not config["api_token"]:
                raise ConfigValidationError(
                    "api_token is required when auth_method is 'token'"
                )
        
        if auth_method == AuthMethod.OAUTH:
            if "oauth_config" not in config or not config["oauth_config"]:
                raise ConfigValidationError(
                    "oauth_config is required when auth_method is 'oauth'"
                )
        
        # Validate browser_session conditional fields
        if connector_mode == ConnectorMode.BROWSER_SESSION:
            if "browser" not in config or not config["browser"]:
                raise ConfigValidationError(
                    "browser field is required when connector_mode is 'browser_session'"
                )
            
            try:
                BrowserType(config["browser"])
            except ValueError:
                valid_browsers = [browser.value for browser in BrowserType]
                raise ConfigValidationError(
                    f"Invalid browser '{config['browser']}'. "
                    f"Must be one of: {', '.join(valid_browsers)}"
                )
        
        # Validate output_credentials conditional field
        output_destination = DestinationType(config["output_destination"])
        # S3 and LOCAL_FILESYSTEM do not require credentials
        if output_destination not in [DestinationType.S3, DestinationType.LOCAL_FILESYSTEM]:
            if "output_credentials" not in config or not config["output_credentials"]:
                raise ConfigValidationError(
                    f"output_credentials is required for output_destination '{output_destination.value}'"
                )
    
    def _dict_to_config(self, config_dict: Dict[str, Any]) -> ConnectorConfig:
        """Convert dictionary to ConnectorConfig object."""
        
        # Convert enum strings to enum values
        connector_mode = ConnectorMode(config_dict["connector_mode"])
        auth_method = AuthMethod(config_dict["auth_method"])
        output_destination = DestinationType(config_dict["output_destination"])
        
        # Handle optional write_mode
        write_mode = WriteMode.OVERWRITE  # Default
        if "write_mode" in config_dict:
            try:
                write_mode = WriteMode(config_dict["write_mode"])
            except ValueError:
                valid_modes = [mode.value for mode in WriteMode]
                raise ConfigValidationError(
                    f"Invalid write_mode '{config_dict['write_mode']}'. "
                    f"Must be one of: {', '.join(valid_modes)}"
                )
        
        # Handle optional refresh_cadence
        refresh_cadence = RefreshCadence.DAILY
        if "refresh_cadence" in config_dict:
            try:
                refresh_cadence = RefreshCadence(config_dict["refresh_cadence"])
            except ValueError:
                valid_cadences = [cadence.value for cadence in RefreshCadence]
                raise ConfigValidationError(
                    f"Invalid refresh_cadence '{config_dict['refresh_cadence']}'. "
                    f"Must be one of: {', '.join(valid_cadences)}"
                )
        
        # Handle optional browser
        browser = None
        if "browser" in config_dict and config_dict["browser"]:
            browser = BrowserType(config_dict["browser"])
        
        return ConnectorConfig(
            source_name=config_dict["source_name"],
            connector_mode=connector_mode,
            target_url=config_dict["target_url"],
            auth_method=auth_method,
            extraction_rules=config_dict["extraction_rules"],
            tenant_id=config_dict["tenant_id"],
            layer_target=config_dict["layer_target"],
            output_destination=output_destination,
            output_path=config_dict["output_path"],
            write_mode=write_mode,
            refresh_cadence=refresh_cadence,
            api_token=config_dict.get("api_token"),
            oauth_config=config_dict.get("oauth_config"),
            browser=browser,
            output_credentials=config_dict.get("output_credentials"),
            crawl_mode=config_dict.get("crawl_mode", "single"),
            max_depth=config_dict.get("max_depth", 1),
            stay_on_domain=config_dict.get("stay_on_domain", True),
            url_pattern_filter=config_dict.get("url_pattern_filter"),
            extract_links_by_type=config_dict.get("extract_links_by_type", "all"),
            max_pages=config_dict.get("max_pages", 10),
            concurrent_crawl=config_dict.get("concurrent_crawl", False),
            max_concurrent=config_dict.get("max_concurrent", 3),
        )
