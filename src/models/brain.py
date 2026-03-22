"""Brain output data models."""

from dataclasses import dataclass
from typing import Optional
from datetime import datetime
from .enums import ProvenanceType, DeduplicationClass


@dataclass
class MarkdownBrain:
    """Markdown brain file with YAML frontmatter.
    
    Patent alignment constraint: Brain output files MUST be .md format only.
    """
    
    # Frontmatter fields
    source_url: str
    extraction_timestamp: datetime
    version: str
    confidence_score: float
    provenance_type: ProvenanceType
    deduplication_classification: DeduplicationClass
    tenant_id: str
    layer: int  # 1, 2, or 3
    content_hash: str  # SHA-256 hash (64-character hex string)
    
    # Content
    markdown_content: str
    
    # Optional frontmatter fields
    author: Optional[str] = None
    intelligence_density: Optional[float] = None
    compression_ratio: Optional[float] = None
    
    def __post_init__(self):
        """Validate brain after initialization."""
        if self.layer not in [1, 2, 3]:
            raise ValueError(f"layer must be 1, 2, or 3, got {self.layer}")
        
        if len(self.content_hash) != 64:
            raise ValueError(f"content_hash must be 64-character hex string, got {len(self.content_hash)} characters")
        
        if not 0.0 <= self.confidence_score <= 100.0:
            raise ValueError(f"confidence_score must be between 0.0 and 100.0, got {self.confidence_score}")
        
        if self.intelligence_density is not None and self.intelligence_density < 0:
            raise ValueError(f"intelligence_density must be non-negative, got {self.intelligence_density}")
        
        if self.compression_ratio is not None and self.compression_ratio <= 0:
            raise ValueError(f"compression_ratio must be positive, got {self.compression_ratio}")
    
    def to_markdown(self) -> str:
        """Convert brain to markdown format with YAML frontmatter."""
        frontmatter_lines = [
            "---",
            f"source_url: {self.source_url}",
            f"extraction_timestamp: {self.extraction_timestamp.isoformat()}",
            f"version: {self.version}",
            f"confidence_score: {self.confidence_score}",
            f"provenance_type: {self.provenance_type.value}",
            f"deduplication_classification: {self.deduplication_classification.value}",
            f"tenant_id: {self.tenant_id}",
            f"layer: {self.layer}",
            f"content_hash: {self.content_hash}",
        ]
        
        if self.author:
            frontmatter_lines.append(f"author: {self.author}")
        
        if self.intelligence_density is not None:
            frontmatter_lines.append(f"intelligence_density: {self.intelligence_density}")
        
        if self.compression_ratio is not None:
            frontmatter_lines.append(f"compression_ratio: {self.compression_ratio}")
        
        frontmatter_lines.append("---")
        
        return "\n".join(frontmatter_lines) + "\n\n" + self.markdown_content
