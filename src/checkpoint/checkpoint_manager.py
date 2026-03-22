"""Checkpoint Manager for progress tracking and recovery."""

import json
import os
import time
from typing import Dict, Any, List, Optional
from datetime import datetime
from dataclasses import dataclass, asdict
from ..error_handling.exceptions import CheckpointRestoreError


@dataclass
class CheckpointData:
    """
    Checkpoint data structure.
    
    Stores: extraction position, partial results, delta state, timestamp, checkpoint ID
    """
    checkpoint_id: str
    timestamp: str
    extraction_position: int  # Current item index being processed
    partial_results: List[Dict[str, Any]]  # Results processed so far
    delta_state: Dict[str, Any]  # Current delta state (content hashes, etc.)
    metadata: Dict[str, Any]  # Additional metadata (source_name, tenant_id, etc.)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert checkpoint data to dictionary."""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'CheckpointData':
        """Create checkpoint data from dictionary."""
        return cls(**data)


class CheckpointManager:
    """
    Manages checkpoints for progress tracking and recovery.
    
    Creates checkpoints at configurable intervals (default: every 100 items or 5 minutes).
    Supports restoration from last successful checkpoint.
    Attempts recovery from previous checkpoint if current is corrupted.
    """
    
    DEFAULT_ITEM_INTERVAL = 100  # Checkpoint every 100 items
    DEFAULT_TIME_INTERVAL = 300  # Checkpoint every 5 minutes (300 seconds)
    
    def __init__(
        self,
        checkpoint_dir: str = '.checkpoints',
        item_interval: int = DEFAULT_ITEM_INTERVAL,
        time_interval: int = DEFAULT_TIME_INTERVAL
    ):
        """
        Initialize checkpoint manager.
        
        Args:
            checkpoint_dir: Directory to store checkpoint files
            item_interval: Create checkpoint every N items (default: 100)
            time_interval: Create checkpoint every N seconds (default: 300)
        """
        self.checkpoint_dir = checkpoint_dir
        self.item_interval = item_interval
        self.time_interval = time_interval
        self.last_checkpoint_time = time.time()
        
        # Create checkpoint directory if it doesn't exist
        os.makedirs(checkpoint_dir, exist_ok=True)
    
    def should_create_checkpoint(
        self,
        items_processed: int,
        current_time: Optional[float] = None
    ) -> bool:
        """
        Determine if checkpoint should be created.
        
        Args:
            items_processed: Number of items processed so far
            current_time: Current time (default: time.time())
            
        Returns:
            True if checkpoint should be created
        """
        if current_time is None:
            current_time = time.time()
        
        # Check item interval
        if items_processed > 0 and items_processed % self.item_interval == 0:
            return True
        
        # Check time interval
        time_elapsed = current_time - self.last_checkpoint_time
        if time_elapsed >= self.time_interval:
            return True
        
        return False
    
    def create_checkpoint(
        self,
        extraction_position: int,
        partial_results: List[Dict[str, Any]],
        delta_state: Dict[str, Any],
        metadata: Dict[str, Any]
    ) -> str:
        """
        Create checkpoint snapshot of current progress.
        
        Args:
            extraction_position: Current item index being processed
            partial_results: Results processed so far
            delta_state: Current delta state (content hashes, etc.)
            metadata: Additional metadata (source_name, tenant_id, etc.)
            
        Returns:
            Checkpoint ID
        """
        # Generate checkpoint ID
        checkpoint_id = f"checkpoint_{int(time.time())}_{extraction_position}"
        timestamp = datetime.now().isoformat()
        
        # Create checkpoint data
        checkpoint_data = CheckpointData(
            checkpoint_id=checkpoint_id,
            timestamp=timestamp,
            extraction_position=extraction_position,
            partial_results=partial_results,
            delta_state=delta_state,
            metadata=metadata
        )
        
        # Write checkpoint to file
        checkpoint_path = self._get_checkpoint_path(checkpoint_id)
        with open(checkpoint_path, 'w') as f:
            json.dump(checkpoint_data.to_dict(), f, indent=2)
        
        # Update last checkpoint time
        self.last_checkpoint_time = time.time()
        
        return checkpoint_id
    
    def restore_checkpoint(self, checkpoint_id: str) -> CheckpointData:
        """
        Restore checkpoint from file.
        
        Args:
            checkpoint_id: Checkpoint ID to restore
            
        Returns:
            CheckpointData object
            
        Raises:
            CheckpointRestoreError: If checkpoint restoration fails
        """
        checkpoint_path = self._get_checkpoint_path(checkpoint_id)
        
        if not os.path.exists(checkpoint_path):
            raise CheckpointRestoreError(
                f"Checkpoint file not found: {checkpoint_path}"
            )
        
        try:
            with open(checkpoint_path, 'r') as f:
                data = json.load(f)
            
            return CheckpointData.from_dict(data)
        
        except (json.JSONDecodeError, KeyError, TypeError) as e:
            raise CheckpointRestoreError(
                f"Failed to restore checkpoint {checkpoint_id}: {e}"
            )
    
    def get_latest_checkpoint(self) -> Optional[str]:
        """
        Get ID of the most recent checkpoint.
        
        Returns:
            Checkpoint ID or None if no checkpoints exist
        """
        checkpoint_files = self._list_checkpoint_files()
        
        if not checkpoint_files:
            return None
        
        # Sort by timestamp (embedded in filename)
        checkpoint_files.sort(reverse=True)
        
        # Extract checkpoint ID from filename
        latest_file = checkpoint_files[0]
        checkpoint_id = latest_file.replace('.json', '')
        
        return checkpoint_id
    
    def attempt_recovery(self) -> Optional[CheckpointData]:
        """
        Attempt to recover from last successful checkpoint.
        
        Falls back to previous checkpoint if current is corrupted.
        
        Returns:
            CheckpointData object or None if no valid checkpoint found
        """
        checkpoint_files = self._list_checkpoint_files()
        
        if not checkpoint_files:
            return None
        
        # Sort by timestamp (newest first)
        checkpoint_files.sort(reverse=True)
        
        # Try each checkpoint until we find a valid one
        for checkpoint_file in checkpoint_files:
            checkpoint_id = checkpoint_file.replace('.json', '')
            
            try:
                return self.restore_checkpoint(checkpoint_id)
            except CheckpointRestoreError:
                # Checkpoint corrupted, try previous one
                continue
        
        # No valid checkpoint found
        return None
    
    def delete_checkpoint(self, checkpoint_id: str) -> None:
        """
        Delete checkpoint file.
        
        Args:
            checkpoint_id: Checkpoint ID to delete
        """
        checkpoint_path = self._get_checkpoint_path(checkpoint_id)
        
        if os.path.exists(checkpoint_path):
            os.remove(checkpoint_path)
    
    def cleanup_old_checkpoints(self, keep_count: int = 5) -> None:
        """
        Delete old checkpoints, keeping only the most recent N.
        
        Args:
            keep_count: Number of recent checkpoints to keep (default: 5)
        """
        checkpoint_files = self._list_checkpoint_files()
        
        if len(checkpoint_files) <= keep_count:
            return
        
        # Sort by timestamp (newest first)
        checkpoint_files.sort(reverse=True)
        
        # Delete old checkpoints
        for checkpoint_file in checkpoint_files[keep_count:]:
            checkpoint_id = checkpoint_file.replace('.json', '')
            self.delete_checkpoint(checkpoint_id)
    
    def _get_checkpoint_path(self, checkpoint_id: str) -> str:
        """Get full path to checkpoint file."""
        return os.path.join(self.checkpoint_dir, f"{checkpoint_id}.json")
    
    def _list_checkpoint_files(self) -> List[str]:
        """List all checkpoint files in checkpoint directory."""
        if not os.path.exists(self.checkpoint_dir):
            return []
        
        files = os.listdir(self.checkpoint_dir)
        return [f for f in files if f.endswith('.json') and f.startswith('checkpoint_')]
