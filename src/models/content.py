"""Content data models."""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from datetime import datetime


@dataclass
class RawContent:
    """Raw extracted content from data sources."""
    
    content: bytes
    source_url: str
    extraction_timestamp: datetime
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __len__(self) -> int:
        """Return size of raw content in bytes."""
        return len(self.content)


@dataclass
class Insight:
    """Individual insight extracted from raw content."""
    
    text: str
    context: Optional[str] = None  # Conditional clauses, exceptions, narrative context
    confidence: float = 0.0
    source_reference: Optional[str] = None
    
    def __post_init__(self):
        """Validate insight after initialization."""
        if not 0.0 <= self.confidence <= 100.0:
            raise ValueError(f"confidence must be between 0.0 and 100.0, got {self.confidence}")


@dataclass
class DistilledIntelligence:
    """Distilled intelligence output from raw content."""
    
    insights: List[Insight]
    raw_size_bytes: int
    distilled_size_bytes: int
    intelligence_density: float  # Verified insights per MB
    compression_ratio: float  # raw_size / distilled_size
    layer: int  # 1, 2, or 3
    role_scope: Optional[str] = None  # For Layer 2/3
    
    def __post_init__(self):
        """Validate distilled intelligence after initialization."""
        if self.layer not in [1, 2, 3]:
            raise ValueError(f"layer must be 1, 2, or 3, got {self.layer}")
        
        if self.raw_size_bytes <= 0:
            raise ValueError(f"raw_size_bytes must be positive, got {self.raw_size_bytes}")
        
        if self.distilled_size_bytes <= 0:
            raise ValueError(f"distilled_size_bytes must be positive, got {self.distilled_size_bytes}")
        
        if self.intelligence_density < 0:
            raise ValueError(f"intelligence_density must be non-negative, got {self.intelligence_density}")
        
        if self.compression_ratio <= 0:
            raise ValueError(f"compression_ratio must be positive, got {self.compression_ratio}")
    
    def __len__(self) -> int:
        """Return size of distilled content in bytes."""
        return self.distilled_size_bytes
