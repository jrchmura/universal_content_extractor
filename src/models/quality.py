"""Quality gate data models."""

from dataclasses import dataclass, field
from typing import List
from datetime import datetime
from .enums import QualityGateStatus


@dataclass
class QualityGateResult:
    """Quality gate validation result."""
    
    status: QualityGateStatus
    confidence_score: float
    threshold: float
    evaluated_at: datetime
    target_layer: int  # 1, 2, or 3
    flagged_items: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Validate quality gate result after initialization."""
        if not 0.0 <= self.confidence_score <= 100.0:
            raise ValueError(f"confidence_score must be between 0.0 and 100.0, got {self.confidence_score}")
        
        if not 0.0 <= self.threshold <= 100.0:
            raise ValueError(f"threshold must be between 0.0 and 100.0, got {self.threshold}")
        
        if self.target_layer not in [1, 2, 3]:
            raise ValueError(f"target_layer must be 1, 2, or 3, got {self.target_layer}")
