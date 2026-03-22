"""Layer 3 Pipeline: L2 → L3 transformation (Strategic Brain generation)."""

import os
from dataclasses import dataclass
from typing import List, Optional
from datetime import datetime

from ..models.brain import MarkdownBrain
from ..models.enums import QualityGateStatus, ProvenanceType, DeduplicationClass
from ..engines.distillation_engine import DistillationEngine
from ..scoring.confidence_scorer import ConfidenceScorer
from ..classification.deduplication_classifier import DeduplicationClassifier
from ..state.delta_state_manager import DeltaStateManager
from ..validation.quality_gate import QualityGate
from ..output.brain_writer import BrainWriter
from ..output.destination_connector import OutputDestinationConnector
from ..access.multi_tenant_controller import MultiTenantAccessController
from ..models.config import OutputDestinationConfig


@dataclass
class Layer3PipelineConfig:
    """Configuration for Layer 3 Pipeline."""
    tenant_id: str
    strategy_domain: str
    l2_brains_path: str  # Path to L2 brains directory
    output_destination_config: OutputDestinationConfig


@dataclass
class PipelineResult:
    """Result of pipeline execution."""
    status: str  # SUCCESS, PARTIAL, FAILED
    output_path: str
    quality_status: QualityGateStatus
    confidence_score: float
    message: Optional[str] = None


class Layer3Pipeline:
    """
    Layer 3 Pipeline: Orchestrates L2→L3 transformation.
    
    Wiring sequence:
    Read L2 Brains → Weight Sources (90/70/30) → DistillationEngine (strategic) →
    ConfidenceScorer → DeduplicationClassifier → DeltaStateManager → QualityGate →
    BrainWriter → OutputDestinationConnector
    
    Output: /brains/L3/{tenant_id}/{strategy_domain}.md
    """
    
    def __init__(self, config: Layer3PipelineConfig):
        """
        Initialize Layer 3 Pipeline.
        
        Args:
            config: Layer 3 pipeline configuration
        """
        self.config = config
        
        # Initialize pipeline components
        self.distillation_engine = DistillationEngine()
        self.confidence_scorer = ConfidenceScorer()
        self.deduplication_classifier = DeduplicationClassifier()
        self.delta_state_manager = DeltaStateManager(state_storage_path='.delta_state')
        self.quality_gate = QualityGate(layer_thresholds={3: 80.0})
        self.brain_writer = BrainWriter()
        self.output_connector = OutputDestinationConnector(config.output_destination_config)
        self.access_controller = MultiTenantAccessController()
    
    def _read_l2_brains(self) -> List[MarkdownBrain]:
        """
        Read all L2 brain files for the tenant.
        
        Returns:
            List of MarkdownBrain objects
        """
        # TODO: Implement actual .md file reading and parsing
        # For now, return empty list (will be implemented when needed)
        return []
    
    def run(self) -> PipelineResult:
        """
        Execute Layer 3 pipeline.
        
        Returns:
            PipelineResult with status, output_path, and metadata
        """
        try:
            # Step 1: Read all L2 brain files for this tenant
            l2_brains = self._read_l2_brains()
            
            if not l2_brains:
                return PipelineResult(
                    status="SKIPPED",
                    output_path="",
                    quality_status=QualityGateStatus.PASS,
                    confidence_score=0.0,
                    message="No L2 brains found for synthesis"
                )
            
            # Step 2: Apply 90/70/30 weighted access model
            # For Layer 3: all L2 brains from same tenant are PRIMARY (0.90 weight)
            weighted_brains = self.access_controller.weight_sources_for_synthesis(
                primary_brains=l2_brains,  # Same tenant, same domain
                related_brains=[],          # Same tenant, related domain (empty for demo)
                general_brains=[]           # Cross-tenant approved (empty for demo)
            )
            
            # Step 3: Synthesize weighted L2 brains into strategic intelligence
            # TODO: Implement distill_weighted() method in DistillationEngine
            # For now, use placeholder content
            from ..models.content import RawContent
            placeholder_content = RawContent(
                content=b"Placeholder for L3 synthesis",
                source_url=f"synthesis://{self.config.strategy_domain}",
                extraction_timestamp=datetime.now()
            )
            distilled_intelligence = self.distillation_engine.distill(placeholder_content)
            
            # Step 4: Calculate content hash for delta detection
            content_hash = self.delta_state_manager.calculate_content_hash(placeholder_content)
            
            # Step 5: Classify for deduplication
            existing_content = []  # TODO: Load from previous L3 extractions
            dedup_classification = self.deduplication_classifier.classify(
                distilled_intelligence,
                existing_content
            )
            
            # Step 6: Build source metadata for confidence scoring
            from ..models.metadata import SourceMetadata
            source_metadata = SourceMetadata(
                source_url=f"synthesis://{self.config.strategy_domain}",
                extraction_timestamp=datetime.now(),
                provenance_type=ProvenanceType.SYSTEM_VERIFIED,
                deduplication_classification=dedup_classification,
                tenant_id=self.config.tenant_id,
                content_hash=content_hash,
                source_authority_score=90.0  # Highest authority for strategic content
            )
            
            # Step 7: Calculate confidence score
            confidence_score = self.confidence_scorer.calculate_confidence(
                distilled_intelligence,
                source_metadata
            )
            
            # Step 8: Check for content changes via delta state
            has_changed = self.delta_state_manager.has_content_changed(
                self.config.strategy_domain,
                content_hash
            )
            
            # If unchanged, skip processing
            if not has_changed:
                return PipelineResult(
                    status="SKIPPED",
                    output_path="",
                    quality_status=QualityGateStatus.PASS,
                    confidence_score=confidence_score.score,
                    message="Content unchanged, skipped processing"
                )
            
            # Step 9: Validate through quality gate
            quality_result = self.quality_gate.validate(
                distilled_intelligence,
                confidence_score,
                3  # Layer 3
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
                    quality_status=QualityGateStatus.FAIL,
                    confidence_score=confidence_score.score,
                    message=f"Quality gate failed, quarantined: {quarantine_id}"
                )
            
            # Step 10: Format brain output (.md with YAML frontmatter)
            brain = self.brain_writer.format_brain(
                distilled_intelligence,
                confidence_score,
                metadata={
                    'source_url': f"synthesis://{self.config.strategy_domain}",
                    'source_name': self.config.strategy_domain,
                    'tenant_id': self.config.tenant_id,
                    'layer': 3,
                    'content_hash': content_hash,
                    'extraction_timestamp': datetime.now(),
                    'deduplication_classification': dedup_classification
                }
            )
            
            # Step 11: Generate output path using MultiTenantAccessController
            # Pattern: /brains/L3/{tenant_id}/{strategy_domain}.md
            output_path = self.access_controller.get_storage_path(
                tenant_id=self.config.tenant_id,
                layer=3,
                resource_name=self.config.strategy_domain
            )
            
            # Step 12: Write to output destination
            self.output_connector.write(brain, output_path)
            
            # Step 13: Store delta state for next run
            self.delta_state_manager.store_state(
                self.config.strategy_domain,
                content_hash,
                datetime.now()
            )
            
            # Determine final status
            if quality_result.status == QualityGateStatus.PARTIAL:
                status = "PARTIAL"
                message = "Quality gate partial, flagged for review"
            else:
                status = "SUCCESS"
                message = "Layer 3 pipeline completed successfully"
            
            return PipelineResult(
                status=status,
                output_path=output_path,
                quality_status=quality_result.status,
                confidence_score=confidence_score.score,
                message=message
            )
        
        except Exception as e:
            return PipelineResult(
                status="FAILED",
                output_path="",
                quality_status=QualityGateStatus.FAIL,
                confidence_score=0.0,
                message=f"Pipeline error: {str(e)}"
            )
