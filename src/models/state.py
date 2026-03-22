"""State management data models."""

from dataclasses import dataclass
from datetime import datetime
from enum import Enum


class ExtractionStatus(str, Enum):
    """Status of extraction run."""
    SUCCESS = "SUCCESS"
    PARTIAL = "PARTIAL"
    FAILED = "FAILED"


@dataclass
class DeltaState:
    """Delta extraction state for change detection.
    
    Patent alignment constraint: SHA-256 content hash MUST be the primary 
    change-detection mechanism — not timestamps or URLs alone.
    """
    
    source_name: str
    last_content_hash: str  # SHA-256 hash (64-character hex string)
    last_extraction_timestamp: datetime
    extraction_count: int
    last_status: ExtractionStatus
    
    def __post_init__(self):
        """Validate delta state after initialization."""
        if len(self.last_content_hash) != 64:
            raise ValueError(f"last_content_hash must be 64-character hex string, got {len(self.last_content_hash)} characters")
        
        if self.extraction_count < 0:
            raise ValueError(f"extraction_count must be non-negative, got {self.extraction_count}")
