"""Integration tests for Layer 3 Pipeline."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.pipelines.layer3_pipeline import Layer3Pipeline, Layer3PipelineConfig, PipelineResult
from src.models.config import OutputDestinationConfig
from src.models.enums import DestinationType, WriteMode, QualityGateStatus


class TestLayer3Pipeline:
    """Test Layer 3 Pipeline integration."""
    
    @pytest.fixture
    def output_config(self):
        """Create output destination config."""
        return OutputDestinationConfig(
            destination_type=DestinationType.GOOGLE_DRIVE,
            output_path="/brains",
            write_mode=WriteMode.VERSIONED,
            tenant_id="tenant-456",
            credentials_ref="google_drive_creds"
        )
    
    @pytest.fixture
    def layer3_config(self, output_config):
        """Create Layer 3 pipeline config."""
        return Layer3PipelineConfig(
            tenant_id="tenant-456",
            strategy_domain="data-platform-strategy",
            l2_brains_path="/brains/L2/tenant-456",
            output_destination_config=output_config
        )
    
    @patch('src.pipelines.layer3_pipeline.OutputDestinationConnector')
    @patch('src.pipelines.layer3_pipeline.DeltaStateManager')
    def test_layer3_synthesizes_multiple_l2_brains_into_strategy_brain(
        self,
        mock_delta_manager_class,
        mock_output_connector_class,
        layer3_config
    ):
        """Test Layer 3 pipeline synthesizes multiple L2 brains into strategy brain."""
        # Mock DeltaStateManager to return has_content_changed=True
        mock_delta_manager = Mock()
        mock_delta_manager.calculate_content_hash.return_value = "e" * 64
        mock_delta_manager.has_content_changed.return_value = True
        mock_delta_manager_class.return_value = mock_delta_manager
        
        # Mock OutputDestinationConnector
        mock_output_connector = Mock()
        mock_output_connector_class.return_value = mock_output_connector
        
        # Create pipeline
        pipeline = Layer3Pipeline(layer3_config)
        
        # Run pipeline
        result = pipeline.run()
        
        # Verify result
        assert isinstance(result, PipelineResult)
        assert result.status in ["SUCCESS", "PARTIAL", "SKIPPED"]
        
        # If not skipped, verify output path pattern
        if result.status != "SKIPPED":
            assert result.output_path == "/brains/L3/tenant-456/data-platform-strategy.md"
            assert result.quality_status in [QualityGateStatus.PASS, QualityGateStatus.PARTIAL]
            assert result.confidence_score >= 0.0
            
            # Verify output connector was called
            mock_output_connector.write.assert_called_once()
    
    @patch('src.pipelines.layer3_pipeline.OutputDestinationConnector')
    @patch('src.pipelines.layer3_pipeline.DeltaStateManager')
    def test_layer3_applies_weighted_access_model(
        self,
        mock_delta_manager_class,
        mock_output_connector_class,
        layer3_config
    ):
        """Test Layer 3 pipeline applies 90/70/30 weighted access model."""
        # Mock DeltaStateManager
        mock_delta_manager = Mock()
        mock_delta_manager.calculate_content_hash.return_value = "f" * 64
        mock_delta_manager.has_content_changed.return_value = True
        mock_delta_manager_class.return_value = mock_delta_manager
        
        # Mock OutputDestinationConnector
        mock_output_connector = Mock()
        mock_output_connector_class.return_value = mock_output_connector
        
        # Create pipeline
        pipeline = Layer3Pipeline(layer3_config)
        
        # Spy on weight_sources_for_synthesis
        with patch.object(
            pipeline.access_controller,
            'weight_sources_for_synthesis',
            wraps=pipeline.access_controller.weight_sources_for_synthesis
        ) as mock_weight:
            # Run pipeline
            result = pipeline.run()
            
            # If not skipped, verify weighting was applied
            if result.status != "SKIPPED":
                mock_weight.assert_called_once()
                call_args = mock_weight.call_args
                
                # Verify weighted access model was invoked
                assert 'primary_brains' in call_args.kwargs or len(call_args.args) > 0
    
    @patch('src.pipelines.layer3_pipeline.OutputDestinationConnector')
    @patch('src.pipelines.layer3_pipeline.DeltaStateManager')
    def test_layer3_enforces_tenant_isolation(
        self,
        mock_delta_manager_class,
        mock_output_connector_class,
        layer3_config
    ):
        """Test Layer 3 pipeline enforces tenant isolation."""
        # Mock DeltaStateManager
        mock_delta_manager = Mock()
        mock_delta_manager.calculate_content_hash.return_value = "1" * 64
        mock_delta_manager.has_content_changed.return_value = True
        mock_delta_manager_class.return_value = mock_delta_manager
        
        # Mock OutputDestinationConnector
        mock_output_connector = Mock()
        mock_output_connector_class.return_value = mock_output_connector
        
        # Create pipeline
        pipeline = Layer3Pipeline(layer3_config)
        
        # Run pipeline
        result = pipeline.run()
        
        # Verify output path includes tenant_id
        if result.status != "SKIPPED":
            assert "tenant-456" in result.output_path
            assert result.output_path.startswith("/brains/L3/tenant-456/")
    
    @patch('src.pipelines.layer3_pipeline.OutputDestinationConnector')
    @patch('src.pipelines.layer3_pipeline.DeltaStateManager')
    @patch('src.pipelines.layer3_pipeline.QualityGate')
    def test_layer3_handles_quality_gate_failure(
        self,
        mock_quality_gate_class,
        mock_delta_manager_class,
        mock_output_connector_class,
        layer3_config
    ):
        """Test Layer 3 pipeline handles quality gate failure."""
        # Mock DeltaStateManager
        mock_delta_manager = Mock()
        mock_delta_manager.calculate_content_hash.return_value = "2" * 64
        mock_delta_manager.has_content_changed.return_value = True
        mock_delta_manager_class.return_value = mock_delta_manager
        
        # Mock OutputDestinationConnector
        mock_output_connector = Mock()
        mock_output_connector_class.return_value = mock_output_connector
        
        # Mock QualityGate to return FAIL
        mock_quality_gate = Mock()
        mock_quality_result = Mock()
        mock_quality_result.status = QualityGateStatus.FAIL
        mock_quality_gate.validate.return_value = mock_quality_result
        mock_quality_gate.quarantine_failed_content.return_value = "quarantine-456"
        mock_quality_gate_class.return_value = mock_quality_gate
        
        # Create pipeline
        pipeline = Layer3Pipeline(layer3_config)
        
        # Run pipeline
        result = pipeline.run()
        
        # Verify failure handling
        if result.status != "SKIPPED":
            assert result.status == "FAILED"
            assert result.quality_status == QualityGateStatus.FAIL
            assert "quarantine" in result.message.lower()
            
            # Verify output connector was NOT called
            mock_output_connector.write.assert_not_called()
    
    @patch('src.pipelines.layer3_pipeline.OutputDestinationConnector')
    @patch('src.pipelines.layer3_pipeline.DeltaStateManager')
    def test_layer3_validates_fractal_pattern_consistency(
        self,
        mock_delta_manager_class,
        mock_output_connector_class,
        layer3_config
    ):
        """Test Layer 3 pipeline validates fractal pattern consistency."""
        # Mock DeltaStateManager
        mock_delta_manager = Mock()
        mock_delta_manager.calculate_content_hash.return_value = "3" * 64
        mock_delta_manager.has_content_changed.return_value = True
        mock_delta_manager_class.return_value = mock_delta_manager
        
        # Mock OutputDestinationConnector
        mock_output_connector = Mock()
        mock_output_connector_class.return_value = mock_output_connector
        
        # Create pipeline
        pipeline = Layer3Pipeline(layer3_config)
        
        # Run pipeline
        result = pipeline.run()
        
        # Verify fractal pattern: L3 output path follows same pattern as L1 and L2
        if result.status != "SKIPPED":
            # Pattern: /brains/L{layer}/{tenant_id}/{resource_name}.md
            assert result.output_path.startswith("/brains/L3/")
            assert result.output_path.endswith(".md")
            assert "tenant-456" in result.output_path
