"""Unit tests for YAMLConfigLoader."""

import pytest
import tempfile
from pathlib import Path
from src.loaders import YAMLConfigLoader
from src.loaders.yaml_loader import ConfigValidationError
from src.models import ConnectorMode, AuthMethod, DestinationType, RefreshCadence, BrowserType


@pytest.fixture
def valid_api_config():
    """Valid API mode configuration."""
    return {
        "source_name": "test-api-source",
        "connector_mode": "api",
        "target_url": "https://api.example.com/data",
        "auth_method": "token",
        "api_token": "test-token-123",
        "extraction_rules": [{"selector": "data", "type": "json"}],
        "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
        "layer_target": 1,
        "output_destination": "s3",
        "output_path": "/brains/L1/",
        "refresh_cadence": "daily",
    }


@pytest.fixture
def valid_browser_config():
    """Valid browser session mode configuration."""
    return {
        "source_name": "test-browser-source",
        "connector_mode": "browser_session",
        "target_url": "https://example.com/dashboard",
        "auth_method": "browser_auth",
        "browser": "chrome",
        "extraction_rules": [{"selector": ".content", "type": "css"}],
        "tenant_id": "550e8400-e29b-41d4-a716-446655440000",
        "layer_target": 1,
        "output_destination": "google_drive",
        "output_path": "Brains/L1/",
        "output_credentials": "google-oauth-creds",
    }


@pytest.fixture
def loader():
    """YAMLConfigLoader instance."""
    return YAMLConfigLoader()


class TestYAMLConfigLoaderValidation:
    """Test configuration validation."""
    
    def test_valid_api_configuration(self, loader, valid_api_config):
        """Test valid API configuration parsing."""
        assert loader.validate_config(valid_api_config) is True
    
    def test_valid_browser_configuration(self, loader, valid_browser_config):
        """Test valid browser session configuration parsing."""
        assert loader.validate_config(valid_browser_config) is True
    
    def test_missing_required_field(self, loader, valid_api_config):
        """Test missing required field detection."""
        del valid_api_config["source_name"]
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_api_config)
        
        assert "Missing required fields: source_name" in str(exc_info.value)
    
    def test_missing_multiple_required_fields(self, loader, valid_api_config):
        """Test missing multiple required fields detection."""
        del valid_api_config["source_name"]
        del valid_api_config["tenant_id"]
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_api_config)
        
        error_msg = str(exc_info.value)
        assert "Missing required fields:" in error_msg
        assert "source_name" in error_msg
        assert "tenant_id" in error_msg
    
    def test_invalid_connector_mode(self, loader, valid_api_config):
        """Test invalid enum value rejection for connector_mode."""
        valid_api_config["connector_mode"] = "invalid_mode"
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_api_config)
        
        assert "Invalid connector_mode 'invalid_mode'" in str(exc_info.value)
        assert "api" in str(exc_info.value)
        assert "browser_session" in str(exc_info.value)
    
    def test_invalid_auth_method(self, loader, valid_api_config):
        """Test invalid enum value rejection for auth_method."""
        valid_api_config["auth_method"] = "invalid_auth"
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_api_config)
        
        assert "Invalid auth_method 'invalid_auth'" in str(exc_info.value)
    
    def test_invalid_output_destination(self, loader, valid_api_config):
        """Test invalid enum value rejection for output_destination."""
        valid_api_config["output_destination"] = "invalid_dest"
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_api_config)
        
        assert "Invalid output_destination 'invalid_dest'" in str(exc_info.value)
    
    def test_invalid_layer_target(self, loader, valid_api_config):
        """Test invalid layer_target value."""
        valid_api_config["layer_target"] = 5
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_api_config)
        
        assert "layer_target must be 1, 2, or 3" in str(exc_info.value)
    
    def test_layer_target_not_integer(self, loader, valid_api_config):
        """Test layer_target must be integer."""
        valid_api_config["layer_target"] = "1"
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_api_config)
        
        assert "layer_target must be 1, 2, or 3" in str(exc_info.value)
    
    def test_extraction_rules_not_list(self, loader, valid_api_config):
        """Test extraction_rules must be a list."""
        valid_api_config["extraction_rules"] = "not a list"
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_api_config)
        
        assert "extraction_rules must be a list" in str(exc_info.value)
    
    def test_extraction_rules_empty(self, loader, valid_api_config):
        """Test extraction_rules cannot be empty."""
        valid_api_config["extraction_rules"] = []
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_api_config)
        
        assert "extraction_rules cannot be empty" in str(exc_info.value)


class TestConditionalFieldValidation:
    """Test conditional field validation."""
    
    def test_token_auth_requires_api_token(self, loader, valid_api_config):
        """Test api_token required when auth_method is 'token'."""
        del valid_api_config["api_token"]
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_api_config)
        
        assert "api_token is required when auth_method is 'token'" in str(exc_info.value)
    
    def test_oauth_requires_oauth_config(self, loader, valid_api_config):
        """Test oauth_config required when auth_method is 'oauth'."""
        valid_api_config["auth_method"] = "oauth"
        del valid_api_config["api_token"]
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_api_config)
        
        assert "oauth_config is required when auth_method is 'oauth'" in str(exc_info.value)
    
    def test_browser_session_requires_browser_field(self, loader, valid_browser_config):
        """Test browser field required when connector_mode is 'browser_session'."""
        del valid_browser_config["browser"]
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_browser_config)
        
        assert "browser field is required when connector_mode is 'browser_session'" in str(exc_info.value)
    
    def test_invalid_browser_type(self, loader, valid_browser_config):
        """Test invalid browser type rejection."""
        valid_browser_config["browser"] = "safari"
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_browser_config)
        
        assert "Invalid browser 'safari'" in str(exc_info.value)
        assert "chrome" in str(exc_info.value)
        assert "firefox" in str(exc_info.value)
    
    def test_non_s3_requires_output_credentials(self, loader, valid_api_config):
        """Test output_credentials required for non-S3 destinations."""
        valid_api_config["output_destination"] = "google_drive"
        
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.validate_config(valid_api_config)
        
        assert "output_credentials is required for output_destination 'google_drive'" in str(exc_info.value)
    
    def test_s3_does_not_require_output_credentials(self, loader, valid_api_config):
        """Test S3 destination does not require output_credentials."""
        valid_api_config["output_destination"] = "s3"
        # No output_credentials field
        
        # Should not raise
        assert loader.validate_config(valid_api_config) is True


class TestYAMLConfigLoaderFileLoading:
    """Test YAML file loading."""
    
    def test_load_valid_yaml_file(self, loader, valid_api_config):
        """Test loading valid YAML configuration file."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            import yaml
            yaml.dump(valid_api_config, f)
            temp_path = f.name
        
        try:
            config = loader.load_config(temp_path)
            
            assert config.source_name == "test-api-source"
            assert config.connector_mode == ConnectorMode.API
            assert config.auth_method == AuthMethod.TOKEN
            assert config.api_token == "test-token-123"
            assert config.layer_target == 1
            assert config.output_destination == DestinationType.S3
            assert config.refresh_cadence == RefreshCadence.DAILY
        finally:
            Path(temp_path).unlink()
    
    def test_load_nonexistent_file(self, loader):
        """Test loading nonexistent file raises error."""
        with pytest.raises(ConfigValidationError) as exc_info:
            loader.load_config("/nonexistent/path/config.yaml")
        
        assert "Configuration file not found" in str(exc_info.value)
    
    def test_load_invalid_yaml(self, loader):
        """Test loading invalid YAML raises error."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write("invalid: yaml: content: [")
            temp_path = f.name
        
        try:
            with pytest.raises(ConfigValidationError) as exc_info:
                loader.load_config(temp_path)
            
            assert "Failed to parse YAML file" in str(exc_info.value)
        finally:
            Path(temp_path).unlink()
    
    def test_load_yaml_with_default_refresh_cadence(self, loader, valid_api_config):
        """Test default refresh_cadence is applied when not specified."""
        del valid_api_config["refresh_cadence"]
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            import yaml
            yaml.dump(valid_api_config, f)
            temp_path = f.name
        
        try:
            config = loader.load_config(temp_path)
            assert config.refresh_cadence == RefreshCadence.DAILY
        finally:
            Path(temp_path).unlink()
    
    def test_load_yaml_with_custom_refresh_cadence(self, loader, valid_api_config):
        """Test custom refresh_cadence is preserved."""
        valid_api_config["refresh_cadence"] = "hourly"
        
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            import yaml
            yaml.dump(valid_api_config, f)
            temp_path = f.name
        
        try:
            config = loader.load_config(temp_path)
            assert config.refresh_cadence == RefreshCadence.HOURLY
        finally:
            Path(temp_path).unlink()
    
    def test_load_browser_session_config(self, loader, valid_browser_config):
        """Test loading browser session configuration."""
        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            import yaml
            yaml.dump(valid_browser_config, f)
            temp_path = f.name
        
        try:
            config = loader.load_config(temp_path)
            
            assert config.source_name == "test-browser-source"
            assert config.connector_mode == ConnectorMode.BROWSER_SESSION
            assert config.browser == BrowserType.CHROME
            assert config.output_destination == DestinationType.GOOGLE_DRIVE
            assert config.output_credentials == "google-oauth-creds"
        finally:
            Path(temp_path).unlink()


class TestConfigObjectCreation:
    """Test ConnectorConfig object creation from dict."""
    
    def test_all_fields_populated(self, loader, valid_api_config):
        """Test all fields are correctly populated in ConnectorConfig."""
        config = loader._dict_to_config(valid_api_config)
        
        assert config.source_name == valid_api_config["source_name"]
        assert config.connector_mode == ConnectorMode.API
        assert config.target_url == valid_api_config["target_url"]
        assert config.auth_method == AuthMethod.TOKEN
        assert config.extraction_rules == valid_api_config["extraction_rules"]
        assert config.tenant_id == valid_api_config["tenant_id"]
        assert config.layer_target == valid_api_config["layer_target"]
        assert config.output_destination == DestinationType.S3
        assert config.output_path == valid_api_config["output_path"]
        assert config.refresh_cadence == RefreshCadence.DAILY
        assert config.api_token == valid_api_config["api_token"]
    
    def test_optional_fields_none_when_missing(self, loader, valid_api_config):
        """Test optional fields are None when not provided."""
        # Remove optional fields
        if "oauth_config" in valid_api_config:
            del valid_api_config["oauth_config"]
        if "browser" in valid_api_config:
            del valid_api_config["browser"]
        if "output_credentials" in valid_api_config:
            del valid_api_config["output_credentials"]
        
        config = loader._dict_to_config(valid_api_config)
        
        assert config.oauth_config is None
        assert config.browser is None
        assert config.output_credentials is None
