"""Delta State Manager component with SHA-256 hashing."""

import hashlib
import json
import os
from datetime import datetime
from typing import Optional
from pathlib import Path
from ..models.content import RawContent, DistilledIntelligence
from ..models.brain import MarkdownBrain
from ..models.state import DeltaState


class DeltaStateManager:
    """
    Manages SHA-256 content hash storage for change detection.
    
    PATENT ALIGNMENT: SHA-256 content hash MUST be the primary change-detection 
    mechanism — not timestamps or URLs alone.
    """
    
    def __init__(self, state_storage_path: str):
        """
        Initialize delta state manager with storage path.
        
        Args:
            state_storage_path: Path to directory for storing delta state files
        """
        self.state_storage_path = state_storage_path
        
        # Create storage directory if it doesn't exist
        Path(state_storage_path).mkdir(parents=True, exist_ok=True)
    
    def calculate_content_hash(self, content: RawContent) -> str:
        """
        Calculate SHA-256 hash of content.
        
        CRITICAL: Uses SHA-256 algorithm as the primary change-detection mechanism.
        
        Args:
            content: Raw content to hash
            
        Returns:
            SHA-256 hash as hexadecimal string (64 characters)
        """
        # Create SHA-256 hash object
        sha256_hash = hashlib.sha256()
        
        # Update hash with content data
        sha256_hash.update(content.content)
        
        # Return hexadecimal digest (64-character string)
        return sha256_hash.hexdigest()
    
    def has_content_changed(self, source_name: str, current_hash: str) -> bool:
        """
        Compare current content hash with stored hash to detect changes.
        
        Uses SHA-256 hash comparison as the primary change-detection mechanism.
        
        Args:
            source_name: Name of the source
            current_hash: SHA-256 hash of current content
            
        Returns:
            True if content has changed, False otherwise
        """
        # Load stored state
        stored_state = self.load_state(source_name)
        
        if stored_state is None:
            # No stored state - content is new
            return True
        
        # Compare hashes (SHA-256 primary change detection)
        return stored_state.last_content_hash != current_hash
    
    def store_state(self, source_name: str, content_hash: str, extraction_timestamp: datetime) -> None:
        """
        Store delta extraction state.
        
        Args:
            source_name: Name of the source
            content_hash: SHA-256 hash of content (64-character hex string)
            extraction_timestamp: Timestamp of extraction
        """
        # Load existing state to get extraction count
        existing_state = self.load_state(source_name)
        extraction_count = existing_state.extraction_count + 1 if existing_state else 1
        
        # Create DeltaState object
        from ..models.state import ExtractionStatus
        state = DeltaState(
            source_name=source_name,
            last_content_hash=content_hash,
            last_extraction_timestamp=extraction_timestamp,
            extraction_count=extraction_count,
            last_status=ExtractionStatus.SUCCESS
        )
        
        # Serialize to JSON
        state_data = {
            "source_name": state.source_name,
            "last_content_hash": state.last_content_hash,
            "last_extraction_timestamp": state.last_extraction_timestamp.isoformat(),
            "extraction_count": state.extraction_count,
            "last_status": state.last_status.value
        }
        
        # Write to file
        state_file_path = self._get_state_file_path(source_name)
        with open(state_file_path, 'w') as f:
            json.dump(state_data, f, indent=2)
    
    def load_state(self, source_name: str) -> Optional[DeltaState]:
        """
        Load stored delta state for a source.
        
        Args:
            source_name: Name of the source
            
        Returns:
            DeltaState object or None if no state exists
        """
        state_file_path = self._get_state_file_path(source_name)
        
        if not os.path.exists(state_file_path):
            return None
        
        try:
            with open(state_file_path, 'r') as f:
                state_data = json.load(f)
            
            # Parse timestamp
            timestamp = datetime.fromisoformat(state_data["last_extraction_timestamp"])
            
            # Parse status
            from ..models.state import ExtractionStatus
            status = ExtractionStatus(state_data["last_status"])
            
            return DeltaState(
                source_name=state_data["source_name"],
                last_content_hash=state_data["last_content_hash"],
                last_extraction_timestamp=timestamp,
                extraction_count=state_data["extraction_count"],
                last_status=status
            )
        except (json.JSONDecodeError, KeyError, ValueError):
            # Invalid state file
            return None
    
    def merge_delta_results(self, existing_brain: MarkdownBrain, delta_content: DistilledIntelligence) -> MarkdownBrain:
        """
        Merge delta extraction results with existing brain output.
        
        Preserves unchanged sections while incorporating new delta content.
        
        Args:
            existing_brain: Existing brain file content
            delta_content: New delta content to merge
            
        Returns:
            Updated MarkdownBrain with merged content
        """
        # Append delta insights to existing content
        delta_section = "\n\n## Delta Update\n\n" + "\n".join(f"- {insight.text}" for insight in delta_content.insights)
        
        # Create updated brain with merged content
        merged_brain = MarkdownBrain(
            source_url=existing_brain.source_url,
            extraction_timestamp=existing_brain.extraction_timestamp,
            version=existing_brain.version,
            confidence_score=existing_brain.confidence_score,
            provenance_type=existing_brain.provenance_type,
            deduplication_classification=existing_brain.deduplication_classification,
            tenant_id=existing_brain.tenant_id,
            layer=existing_brain.layer,
            content_hash=existing_brain.content_hash,
            markdown_content=existing_brain.markdown_content + delta_section,
            author=existing_brain.author,
            intelligence_density=existing_brain.intelligence_density,
            compression_ratio=existing_brain.compression_ratio
        )
        
        return merged_brain
    
    def _get_state_file_path(self, source_name: str) -> str:
        """
        Get file path for storing state for a source.
        
        Args:
            source_name: Name of the source
            
        Returns:
            Full path to state file
        """
        # Sanitize source name for filename
        safe_name = source_name.replace('/', '_').replace('\\', '_').replace(':', '_')
        return os.path.join(self.state_storage_path, f"{safe_name}.json")
