"""Metadata data models."""

from dataclasses import dataclass, field
from typing import Optional, Dict
from datetime import datetime
from .enums import ProvenanceType, ReviewStatus, DeduplicationClass


@dataclass
class SourceMetadata:
    """Source metadata for content items."""
    
    source_url: str
    extraction_timestamp: datetime
    provenance_type: ProvenanceType
    deduplication_classification: DeduplicationClass
    tenant_id: str
    content_hash: str  # SHA-256 hash (64-character hex string)
    source_authority_score: float
    author: Optional[str] = None
    version: Optional[str] = None
    
    def __post_init__(self):
        """Validate metadata after initialization."""
        if len(self.content_hash) != 64:
            raise ValueError(f"content_hash must be 64-character hex string, got {len(self.content_hash)} characters")
        
        if not 0.0 <= self.source_authority_score <= 100.0:
            raise ValueError(f"source_authority_score must be between 0.0 and 100.0, got {self.source_authority_score}")


@dataclass
class ConfidenceScore:
    """Confidence score with provenance-based capping.
    
    CRITICAL: Implements 40/30/20/10 formula with provenance_type and cap fields.
    Patent alignment constraint: ConfidenceScore data model MUST include 
    provenance_type (system_verified | user_asserted) and cap (75 max for user_asserted) fields.
    """
    
    score: float  # Final confidence score (after capping), range 0.0-100.0
    provenance_type: ProvenanceType
    review_status: ReviewStatus
    component_scores: Dict[str, float]  # data_consistency, source_authority, recency, cross_validation
    calculated_at: datetime
    cap: Optional[int] = None  # 75 if provenance_type="user_asserted", None otherwise
    
    def __post_init__(self):
        """Validate confidence score after initialization."""
        if not 0.0 <= self.score <= 100.0:
            raise ValueError(f"score must be between 0.0 and 100.0, got {self.score}")
        
        # Validate component scores
        required_components = {"data_consistency", "source_authority", "recency", "cross_validation"}
        if set(self.component_scores.keys()) != required_components:
            raise ValueError(f"component_scores must contain exactly {required_components}")
        
        for component, value in self.component_scores.items():
            if not 0.0 <= value <= 100.0:
                raise ValueError(f"{component} must be between 0.0 and 100.0, got {value}")
        
        # Validate cap field based on provenance_type
        if self.provenance_type == ProvenanceType.USER_ASSERTED:
            if self.cap != 75:
                raise ValueError(f"cap must be 75 for user_asserted provenance, got {self.cap}")
            if self.score > 75:
                raise ValueError(f"score cannot exceed 75 for user_asserted provenance, got {self.score}")
        else:  # system_verified
            if self.cap is not None:
                raise ValueError(f"cap must be None for system_verified provenance, got {self.cap}")
