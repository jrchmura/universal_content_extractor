"""Integration tests for Layer 1 Pipeline."""

import pytest
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock
from src.pipelines.layer1_pipeline import Layer1Pipeline, PipelineResult
from src.loaders.yaml_loader import YAMLConfigLoader
from src.models.enums import DestinationType, QualityGateStatus
from src.models.content import RawContent
from src.connectors.api_connector import APIConnector


class TestLayer1PipelineIntegration:
    """Integration tests for Layer 1 Pipeline."""
    
    @patch('src.pipelines.layer1_pipeline.DeltaStateManager')
    @patch('src.pipelines.layer1_pipeline.APIConnector')
    @patch('src.pipelines.layer1_pipeline.OutputDestinationConnector')
    def test_layer1_pipeline_writes_brain_to_google_drive(
        self,
        mock_output_connector_class,
        mock_api_connector_class,
        mock_delta_state_class
    ):
        """
        CRITICAL DEMO TEST: End-to-end proof that source → distilled .md brain in Google Drive.
        
        This test validates the complete Layer 1 pipeline wiring.
        """
        # Load demo configuration
        loader = YAMLConfigLoader()
        config = loader.load_config('tests/fixtures/google_drive_demo.yaml')
        
        # Mock API connector to return sample data
        mock_connector = Mock(spec=APIConnector)
        mock_connector.connect.return_value = Mock()  # Mock connection object
        mock_connector.extract_content.return_value = RawContent(
            content=b'Sample API response content for distillation',
            source_url='https://api.example.com/data',
            extraction_timestamp=datetime.now(),
            metadata={'source': 'api'}
        )
        mock_api_connector_class.return_value = mock_connector
        
        # Mock delta state manager to indicate content HAS changed
        mock_delta = Mock()
        mock_delta.calculate_content_hash.return_value = 'a' * 64  # Valid SHA-256 hash
        mock_delta.has_content_changed.return_value = True  # Content has changed
        mock_delta_state_class.return_value = mock_delta
        
        # Mock output connector
        mock_output = Mock()
        mock_output.write.return_value = 'mock_file_id_12345'
        mock_output_connector_class.return_value = mock_output
        
        # Create and run pipeline
        pipeline = Layer1Pipeline(config)
        result = pipeline.run()
        
        # CRITICAL ASSERTIONS for demo
        assert result.status in ["SUCCESS", "PARTIAL"]
        assert result.output_path.startswith("/brains/L1/")
        assert result.output_path.endswith(".md")
        assert result.destination == DestinationType.GOOGLE_DRIVE
        
        # Verify output path pattern: /brains/L1/{tenant_id}/{source_name}.md
        assert "demo-tenant-001" in result.output_path
        assert "demo-api-source" in result.output_path
        
        # Verify write was called
        mock_output.write.assert_called_once()
        
        # Verify brain content structure
        brain_arg = mock_output.write.call_args[0][0]
        assert brain_arg.markdown_content is not None
        assert brain_arg.source_url == 'https://api.example.com/data'
        assert brain_arg.tenant_id == 'demo-tenant-001'
        assert brain_arg.layer == 1
        assert len(brain_arg.content_hash) == 64  # SHA-256 hash
        
        # Verify to_markdown() generates proper frontmatter
        markdown_output = brain_arg.to_markdown()
        assert '---' in markdown_output  # YAML frontmatter delimiters
        assert 'source_url:' in markdown_output
        assert 'confidence_score:' in markdown_output
    
    @patch('src.pipelines.layer1_pipeline.OutputDestinationConnector')
    @patch('src.pipelines.layer1_pipeline.ExtractionEngine')
    def test_layer1_pipeline_quality_gate_fail_halts_processing(
        self,
        mock_extraction_engine_class,
        mock_output_connector_class
    ):
        """Test that FAIL status halts processing and does NOT call BrainWriter."""
        loader = YAMLConfigLoader()
        config = loader.load_config('tests/fixtures/google_drive_demo.yaml')
        
        # Mock extraction engine to return low-quality content
        mock_extraction_engine = Mock()
        mock_extraction_engine.extract.return_value = RawContent(
            content=b'x',  # Minimal content → low confidence
            source_url='https://api.example.com/data',
            extraction_timestamp=datetime.now(),
            metadata={}
        )
        mock_extraction_engine_class.return_value = mock_extraction_engine
        
        mock_output = Mock()
        mock_output_connector_class.return_value = mock_output
        
        # Patch confidence scorer to return low score
        with patch('src.pipelines.layer1_pipeline.ConfidenceScorer') as mock_scorer_class:
            mock_scorer = Mock()
            mock_score = Mock()
            mock_score.score = 50.0  # Below threshold
            mock_score.review_status = Mock()
            mock_score.review_status.value = 'ESCALATE'
            mock_score.provenance_type = Mock()
            mock_score.provenance_type.value = 'system_verified'
            mock_scorer.calculate_confidence.return_value = mock_score
            mock_scorer_class.return_value = mock_scorer
            
            # Create pipeline (connector will be mocked via ExtractionEngine)
            pipeline = Layer1Pipeline(config)
            result = pipeline.run()
            
            # CRITICAL: FAIL status should NOT write output
            assert result.status == "FAILED"
            assert result.quality_status == QualityGateStatus.FAIL
            assert "quarantined" in result.message.lower()
            
            # Verify write was NOT called
            mock_output.write.assert_not_called()
    
    @patch('src.pipelines.layer1_pipeline.OutputDestinationConnector')
    @patch('src.pipelines.layer1_pipeline.DeltaStateManager')
    @patch('src.pipelines.layer1_pipeline.ExtractionEngine')
    def test_layer1_pipeline_quality_gate_partial_writes_with_flag(
        self,
        mock_extraction_engine_class,
        mock_delta_state_class,
        mock_output_connector_class
    ):
        """Test that PARTIAL status writes brain but flags for review."""
        loader = YAMLConfigLoader()
        config = loader.load_config('tests/fixtures/google_drive_demo.yaml')
        
        # Mock extraction engine
        mock_extraction_engine = Mock()
        mock_extraction_engine.extract.return_value = RawContent(
            content=b'Sample content',
            source_url='https://api.example.com/data',
            extraction_timestamp=datetime.now(),
            metadata={}
        )
        mock_extraction_engine_class.return_value = mock_extraction_engine
        
        # Mock delta state manager to indicate content HAS changed
        mock_delta = Mock()
        mock_delta.calculate_content_hash.return_value = 'b' * 64
        mock_delta.has_content_changed.return_value = True
        mock_delta_state_class.return_value = mock_delta
        
        mock_output = Mock()
        mock_output_connector_class.return_value = mock_output
        
        # Patch confidence scorer to return HUMAN_REVIEW status
        with patch('src.pipelines.layer1_pipeline.ConfidenceScorer') as mock_scorer_class:
            from src.models.enums import ReviewStatus
            mock_scorer = Mock()
            mock_score = Mock()
            mock_score.score = 85.0  # Above threshold
            mock_score.review_status = ReviewStatus.HUMAN_REVIEW  # Use enum directly
            mock_score.provenance_type = Mock()
            mock_score.provenance_type.value = 'system_verified'
            mock_scorer.calculate_confidence.return_value = mock_score
            mock_scorer_class.return_value = mock_scorer
            
            # Create pipeline
            pipeline = Layer1Pipeline(config)
            result = pipeline.run()
            
            # PARTIAL should write output
            assert result.status == "PARTIAL"
            assert result.quality_status == QualityGateStatus.PARTIAL
            assert "flagged for review" in result.message.lower()
            
            # Verify write WAS called
            mock_output.write.assert_called_once()
    
    @patch('src.pipelines.layer1_pipeline.OutputDestinationConnector')
    @patch('src.pipelines.layer1_pipeline.ExtractionEngine')
    def test_layer1_pipeline_skips_unchanged_content(
        self,
        mock_extraction_engine_class,
        mock_output_connector_class
    ):
        """Test that pipeline skips processing if content hash unchanged."""
        loader = YAMLConfigLoader()
        config = loader.load_config('tests/fixtures/google_drive_demo.yaml')
        
        # Mock extraction engine
        mock_extraction_engine = Mock()
        mock_extraction_engine.extract.return_value = RawContent(
            content=b'Sample content',
            source_url='https://api.example.com/data',
            extraction_timestamp=datetime.now(),
            metadata={}
        )
        mock_extraction_engine_class.return_value = mock_extraction_engine
        
        mock_output = Mock()
        mock_output_connector_class.return_value = mock_output
        
        # Patch delta state manager to indicate no change
        with patch('src.pipelines.layer1_pipeline.DeltaStateManager') as mock_delta_class:
            mock_delta = Mock()
            mock_delta.calculate_content_hash.return_value = 'abc123' + '0' * 58  # 64 chars
            mock_delta.has_content_changed.return_value = False  # No change
            mock_delta_class.return_value = mock_delta
            
            # Create pipeline
            pipeline = Layer1Pipeline(config)
            result = pipeline.run()
            
            # Should skip processing
            assert result.status == "SKIPPED"
            assert "unchanged" in result.message.lower()
            
            # Verify write was NOT called
            mock_output.write.assert_not_called()
    
    @patch('src.pipelines.layer1_pipeline.OutputDestinationConnector')
    @patch('src.pipelines.layer1_pipeline.DeltaStateManager')
    @patch('src.pipelines.layer1_pipeline.ExtractionEngine')
    def test_layer1_pipeline_supports_browser_mode(
        self,
        mock_extraction_engine_class,
        mock_delta_state_class,
        mock_output_connector_class
    ):
        """Test that pipeline supports browser_session connector mode."""
        # Create browser mode config
        loader = YAMLConfigLoader()
        config = loader.load_config('tests/fixtures/google_drive_demo.yaml')
        
        # Modify to browser mode
        from src.models.enums import ConnectorMode
        config.connector_mode = ConnectorMode.BROWSER_SESSION
        config.browser = 'chrome'
        
        # Mock extraction engine
        mock_extraction_engine = Mock()
        mock_extraction_engine.extract.return_value = RawContent(
            content=b'Browser-rendered content',
            source_url='https://example.com/page',
            extraction_timestamp=datetime.now(),
            metadata={}
        )
        mock_extraction_engine_class.return_value = mock_extraction_engine
        
        # Mock delta state manager to indicate content HAS changed
        mock_delta = Mock()
        mock_delta.calculate_content_hash.return_value = 'c' * 64
        mock_delta.has_content_changed.return_value = True
        mock_delta_state_class.return_value = mock_delta
        
        mock_output = Mock()
        mock_output_connector_class.return_value = mock_output
        
        # Create pipeline
        pipeline = Layer1Pipeline(config)
        result = pipeline.run()
        
        # Should succeed with browser mode
        assert result.status in ["SUCCESS", "PARTIAL"]
        assert result.output_path.startswith("/brains/L1/")
