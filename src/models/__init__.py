"""Data models for Universal Content Extractor."""

from .enums import (
    ConnectorMode,
    AuthMethod,
    ProvenanceType,
    ReviewStatus,
    DeduplicationClass,
    QualityGateStatus,
    DestinationType,
    WriteMode,
    RefreshCadence,
    BrowserType,
)
from .config import ConnectorConfig, OutputDestinationConfig
from .content import RawContent, DistilledIntelligence, Insight
from .metadata import SourceMetadata, ConfidenceScore
from .brain import MarkdownBrain
from .state import DeltaState
from .quality import QualityGateResult

__all__ = [
    # Enums
    "ConnectorMode",
    "AuthMethod",
    "ProvenanceType",
    "ReviewStatus",
    "DeduplicationClass",
    "QualityGateStatus",
    "DestinationType",
    "WriteMode",
    "RefreshCadence",
    "BrowserType",
    # Config
    "ConnectorConfig",
    "OutputDestinationConfig",
    # Content
    "RawContent",
    "DistilledIntelligence",
    "Insight",
    # Metadata
    "SourceMetadata",
    "ConfidenceScore",
    # Brain
    "MarkdownBrain",
    # State
    "DeltaState",
    # Quality
    "QualityGateResult",
]
