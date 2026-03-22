"""Layer 1 Pipeline: L0 → L1 transformation (Source Brain generation)."""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime

from ..models.config import ConnectorConfig
from ..models.enums import DestinationType, QualityGateStatus, ConnectorMode
from ..connectors.api_connector import APIConnector
from ..connectors.browser_connector import BrowserSessionConnector
from ..engines.extraction_engine import ExtractionEngine
from ..engines.distillation_engine import DistillationEngine
from ..scoring.confidence_scorer import ConfidenceScorer
from ..classification.deduplication_classifier import DeduplicationClassifier
from ..state.delta_state_manager import DeltaStateManager
from ..validation.quality_gate import QualityGate
from ..output.brain_writer import BrainWriter
from ..output.destination_connector import OutputDestinationConnector
from ..access.multi_tenant_controller import MultiTenantAccessController


@dataclass
class PipelineResult:
    """Result of pipeline execution."""
    status: str  # SUCCESS, PARTIAL, FAILED
    output_path: str
    destination: DestinationType
    quality_status: QualityGateStatus
    confidence_score: float
    message: Optional[str] = None


class Layer1Pipeline:
    """
    Layer 1 Pipeline: Orchestrates L0→L1 transformation.
    
    Wiring sequence:
    ExtractionEngine → DistillationEngine → ConfidenceScorer →
    DeduplicationClassifier → DeltaStateManager → QualityGate →
    BrainWriter → OutputDestinationConnector
    
    Output: /brains/L1/{tenant_id}/{source_name}.md
    """
    
    def __init__(self, config: ConnectorConfig, connector=None):
        """
        Initialize Layer 1 Pipeline.
        
        Args:
            config: Connector configuration (YAML-loaded)
            connector: Optional pre-initialized connector (for testing)
        """
        self.config = config
        self._injected_connector = connector
        
        # Initialize connector
        connector = self._init_connector()
        
        # Initialize pipeline components
        self.extraction_engine = ExtractionEngine(connector)
        self.distillation_engine = DistillationEngine()
        self.confidence_scorer = ConfidenceScorer()
        self.deduplication_classifier = DeduplicationClassifier()
        self.delta_state_manager = DeltaStateManager(state_storage_path='.delta_state')
        self.quality_gate = QualityGate(layer_thresholds={1: 70.0})
        self.brain_writer = BrainWriter()
        
        # Build output destination config from connector config
        from ..models.config import OutputDestinationConfig
        output_config = OutputDestinationConfig(
            destination_type=config.output_destination,
            output_path=config.output_path,
            write_mode=config.write_mode,
            tenant_id=config.tenant_id,
            credentials_ref=config.output_credentials
        )
        self.output_connector = OutputDestinationConnector(output_config)
        self.access_controller = MultiTenantAccessController()
    
    def _init_connector(self):
        """
        Initialize connector based on mode.
        
        Returns:
            Initialized connector (APIConnector or BrowserSessionConnector)
        """
        # Support pre-injected connectors for testing
        if hasattr(self, '_injected_connector') and self._injected_connector is not None:
            return self._injected_connector
        
        mode = self.config.connector_mode
        if mode == ConnectorMode.API:
            return APIConnector(self.config)
        elif mode == ConnectorMode.BROWSER_SESSION:
            return BrowserSessionConnector(self.config)
        else:
            raise ValueError(f"Unsupported connector mode: {mode}")
    
    def run(self) -> PipelineResult:
        """
        Execute Layer 1 pipeline.
        
        Returns:
            PipelineResult with status, output_path, and metadata
        """
        try:
            # Step 1: Extract raw content from source
            raw_content = self.extraction_engine.extract()
            
            # Step 2: Distill raw content into intelligence
            distilled_intelligence = self.distillation_engine.distill(raw_content)
            
            # Step 3: Calculate content hash for delta detection (using raw content)
            content_hash = self.delta_state_manager.calculate_content_hash(raw_content)
            
            # Step 4: Classify for deduplication
            # Load existing content for comparison (if any)
            existing_content = []  # TODO: Load from previous extractions
            dedup_classification = self.deduplication_classifier.classify(
                distilled_intelligence,
                existing_content
            )
            
            # Step 5: Build source metadata for confidence scoring
            from ..models.metadata import SourceMetadata
            from ..models.enums import ProvenanceType
            source_metadata = SourceMetadata(
                source_url=self.config.target_url,
                extraction_timestamp=datetime.now(),
                provenance_type=ProvenanceType.SYSTEM_VERIFIED,
                deduplication_classification=dedup_classification,
                tenant_id=self.config.tenant_id,
                content_hash=content_hash,
                source_authority_score=80.0  # Default authority score
            )
            
            # Step 6: Calculate confidence score
            confidence_score = self.confidence_scorer.calculate_confidence(
                distilled_intelligence,
                source_metadata
            )
            
            # Step 7: Check for content changes via delta state
            has_changed = self.delta_state_manager.has_content_changed(
                self.config.source_name,
                content_hash
            )
            
            # If unchanged, skip processing
            if not has_changed:
                return PipelineResult(
                    status="SKIPPED",
                    output_path="",
                    destination=self.config.output_destination,
                    quality_status=QualityGateStatus.PASS,
                    confidence_score=confidence_score.score,
                    message="Content unchanged, skipped processing"
                )
            
            # Step 8: Validate through quality gate
            quality_result = self.quality_gate.validate(
                distilled_intelligence,
                confidence_score,
                self.config.layer_target
            )
            
            # CRITICAL: If FAIL, quarantine and halt (do NOT call BrainWriter)
            if quality_result.status == QualityGateStatus.FAIL:
                quarantine_id = self.quality_gate.quarantine_failed_content(
                    distilled_intelligence,
                    quality_result
                )
                self.quality_gate.alert_operator(quality_result)
                
                return PipelineResult(
                    status="FAILED",
                    output_path="",
                    destination=self.config.output_destination,
                    quality_status=QualityGateStatus.FAIL,
                    confidence_score=confidence_score.score,
                    message=f"Quality gate failed, quarantined: {quarantine_id}"
                )
            
            # Step 9: Format brain output (.md with YAML frontmatter)
            brain = self.brain_writer.format_brain(
                distilled_intelligence,
                confidence_score,
                metadata={
                    'source_url': self.config.target_url,
                    'source_name': self.config.source_name,
                    'tenant_id': self.config.tenant_id,
                    'layer': self.config.layer_target,
                    'content_hash': content_hash,
                    'extraction_timestamp': datetime.now(),
                    'deduplication_classification': dedup_classification
                }
            )
            
            # Step 10: Generate output path using MultiTenantAccessController
            # Pattern: /brains/L1/{tenant_id}/{source_name}.md
            output_path = self.access_controller.get_storage_path(
                tenant_id=self.config.tenant_id,
                layer=self.config.layer_target,
                resource_name=self.config.source_name
            )
            
            # Step 11: Write to output destination
            self.output_connector.write(brain, output_path)
            
            # Step 12: Store delta state for next run
            self.delta_state_manager.store_state(
                self.config.source_name,
                content_hash,
                datetime.now()
            )
            
            # Determine final status
            if quality_result.status == QualityGateStatus.PARTIAL:
                status = "PARTIAL"
                message = "Quality gate partial, flagged for review"
            else:
                status = "SUCCESS"
                message = "Pipeline completed successfully"
            
            return PipelineResult(
                status=status,
                output_path=output_path,
                destination=self.config.output_destination,
                quality_status=quality_result.status,
                confidence_score=confidence_score.score,
                message=message
            )
        
        except Exception as e:
            return PipelineResult(
                status="FAILED",
                output_path="",
                destination=self.config.output_destination,
                quality_status=QualityGateStatus.FAIL,
                confidence_score=0.0,
                message=f"Pipeline error: {str(e)}"
            )
