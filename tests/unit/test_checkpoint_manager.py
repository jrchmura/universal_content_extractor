"""Unit tests for CheckpointManager."""

import pytest
import os
import tempfile
import shutil
import time
from src.checkpoint.checkpoint_manager import CheckpointManager, CheckpointData
from src.error_handling.exceptions import CheckpointRestoreError


class TestCheckpointManagerInitialization:
    """Test CheckpointManager initialization."""
    
    def test_init_creates_checkpoint_directory(self):
        """Test that initialization creates checkpoint directory."""
        temp_dir = tempfile.mkdtemp()
        checkpoint_dir = os.path.join(temp_dir, 'checkpoints')
        
        try:
            manager = CheckpointManager(checkpoint_dir=checkpoint_dir)
            assert os.path.exists(checkpoint_dir)
        finally:
            shutil.rmtree(temp_dir)
    
    def test_init_with_custom_intervals(self):
        """Test initialization with custom intervals."""
        manager = CheckpointManager(item_interval=50, time_interval=600)
        assert manager.item_interval == 50
        assert manager.time_interval == 600


class TestCheckpointCreation:
    """Test checkpoint creation."""
    
    def setup_method(self):
        """Set up temporary directory for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.manager = CheckpointManager(checkpoint_dir=self.temp_dir)
    
    def teardown_method(self):
        """Clean up temporary directory."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_create_checkpoint(self):
        """Test creating a checkpoint."""
        checkpoint_id = self.manager.create_checkpoint(
            extraction_position=50,
            partial_results=[{'id': 1}, {'id': 2}],
            delta_state={'hash': 'abc123'},
            metadata={'source': 'test'}
        )
        
        assert checkpoint_id.startswith('checkpoint_')
        assert '_50' in checkpoint_id
        
        # Verify checkpoint file exists
        checkpoint_path = os.path.join(self.temp_dir, f"{checkpoint_id}.json")
        assert os.path.exists(checkpoint_path)
    
    def test_create_checkpoint_updates_last_checkpoint_time(self):
        """Test that creating checkpoint updates last checkpoint time."""
        initial_time = self.manager.last_checkpoint_time
        time.sleep(0.1)
        
        self.manager.create_checkpoint(
            extraction_position=10,
            partial_results=[],
            delta_state={},
            metadata={}
        )
        
        assert self.manager.last_checkpoint_time > initial_time


class TestCheckpointRestoration:
    """Test checkpoint restoration."""
    
    def setup_method(self):
        """Set up temporary directory for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.manager = CheckpointManager(checkpoint_dir=self.temp_dir)
    
    def teardown_method(self):
        """Clean up temporary directory."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_create_and_restore_checkpoint_round_trip(self):
        """Test creating and restoring checkpoint (round-trip)."""
        # Create checkpoint
        partial_results = [{'id': 1, 'data': 'test1'}, {'id': 2, 'data': 'test2'}]
        delta_state = {'content_hash': 'abc123', 'timestamp': '2024-01-01'}
        metadata = {'source_name': 'test-source', 'tenant_id': 'tenant-123'}
        
        checkpoint_id = self.manager.create_checkpoint(
            extraction_position=75,
            partial_results=partial_results,
            delta_state=delta_state,
            metadata=metadata
        )
        
        # Restore checkpoint
        restored = self.manager.restore_checkpoint(checkpoint_id)
        
        # Verify all data matches
        assert restored.checkpoint_id == checkpoint_id
        assert restored.extraction_position == 75
        assert restored.partial_results == partial_results
        assert restored.delta_state == delta_state
        assert restored.metadata == metadata
        assert restored.timestamp is not None
    
    def test_restore_nonexistent_checkpoint_raises_error(self):
        """Test that restoring nonexistent checkpoint raises error."""
        with pytest.raises(CheckpointRestoreError) as exc_info:
            self.manager.restore_checkpoint('nonexistent_checkpoint')
        
        assert 'not found' in str(exc_info.value)
    
    def test_restore_corrupted_checkpoint_raises_error(self):
        """Test that restoring corrupted checkpoint raises error."""
        # Create corrupted checkpoint file
        checkpoint_id = 'checkpoint_corrupted'
        checkpoint_path = os.path.join(self.temp_dir, f"{checkpoint_id}.json")
        
        with open(checkpoint_path, 'w') as f:
            f.write("invalid json {{{")
        
        with pytest.raises(CheckpointRestoreError):
            self.manager.restore_checkpoint(checkpoint_id)


class TestCheckpointRecovery:
    """Test checkpoint recovery."""
    
    def setup_method(self):
        """Set up temporary directory for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.manager = CheckpointManager(checkpoint_dir=self.temp_dir)
    
    def teardown_method(self):
        """Clean up temporary directory."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_attempt_recovery_returns_latest_valid_checkpoint(self):
        """Test that recovery returns latest valid checkpoint."""
        # Create multiple checkpoints
        checkpoint_id1 = self.manager.create_checkpoint(10, [], {}, {})
        time.sleep(0.1)
        checkpoint_id2 = self.manager.create_checkpoint(20, [], {}, {})
        time.sleep(0.1)
        checkpoint_id3 = self.manager.create_checkpoint(30, [], {}, {})
        
        # Attempt recovery
        recovered = self.manager.attempt_recovery()
        
        # Should return latest checkpoint
        assert recovered is not None
        assert recovered.checkpoint_id == checkpoint_id3
        assert recovered.extraction_position == 30
    
    def test_attempt_recovery_skips_corrupted_checkpoint(self):
        """Test that recovery skips corrupted checkpoint and uses previous."""
        # Create valid checkpoint
        checkpoint_id1 = self.manager.create_checkpoint(10, [], {}, {})
        time.sleep(0.1)
        
        # Create corrupted checkpoint (newer)
        checkpoint_id2 = 'checkpoint_999999999_20'
        checkpoint_path = os.path.join(self.temp_dir, f"{checkpoint_id2}.json")
        with open(checkpoint_path, 'w') as f:
            f.write("corrupted")
        
        # Attempt recovery should skip corrupted and return valid
        recovered = self.manager.attempt_recovery()
        
        assert recovered is not None
        assert recovered.checkpoint_id == checkpoint_id1
        assert recovered.extraction_position == 10
    
    def test_attempt_recovery_returns_none_when_no_checkpoints(self):
        """Test that recovery returns None when no checkpoints exist."""
        recovered = self.manager.attempt_recovery()
        assert recovered is None


class TestCheckpointScheduling:
    """Test checkpoint scheduling logic."""
    
    def test_should_create_checkpoint_by_item_interval(self):
        """Test checkpoint triggering by item interval."""
        manager = CheckpointManager(item_interval=100)
        
        # Should trigger at multiples of 100
        assert manager.should_create_checkpoint(100) is True
        assert manager.should_create_checkpoint(200) is True
        assert manager.should_create_checkpoint(50) is False
        assert manager.should_create_checkpoint(150) is False
    
    def test_should_create_checkpoint_by_time_interval(self):
        """Test checkpoint triggering by time interval."""
        manager = CheckpointManager(time_interval=2)  # 2 seconds
        
        current_time = time.time()
        
        # Should not trigger immediately
        assert manager.should_create_checkpoint(50, current_time) is False
        
        # Should trigger after time interval
        future_time = current_time + 3
        assert manager.should_create_checkpoint(50, future_time) is True
    
    def test_get_latest_checkpoint(self):
        """Test getting latest checkpoint ID."""
        temp_dir = tempfile.mkdtemp()
        manager = CheckpointManager(checkpoint_dir=temp_dir)
        
        try:
            # No checkpoints initially
            assert manager.get_latest_checkpoint() is None
            
            # Create checkpoints
            checkpoint_id1 = manager.create_checkpoint(10, [], {}, {})
            time.sleep(0.1)
            checkpoint_id2 = manager.create_checkpoint(20, [], {}, {})
            
            # Should return latest
            latest = manager.get_latest_checkpoint()
            assert latest == checkpoint_id2
        finally:
            shutil.rmtree(temp_dir)


class TestCheckpointCleanup:
    """Test checkpoint cleanup."""
    
    def test_cleanup_old_checkpoints(self):
        """Test cleaning up old checkpoints."""
        temp_dir = tempfile.mkdtemp()
        manager = CheckpointManager(checkpoint_dir=temp_dir)
        
        try:
            # Create 10 checkpoints
            for i in range(10):
                manager.create_checkpoint(i * 10, [], {}, {})
                time.sleep(0.01)
            
            # Cleanup, keeping only 5
            manager.cleanup_old_checkpoints(keep_count=5)
            
            # Should have exactly 5 checkpoints
            checkpoint_files = manager._list_checkpoint_files()
            assert len(checkpoint_files) == 5
        finally:
            shutil.rmtree(temp_dir)
    
    def test_delete_checkpoint(self):
        """Test deleting specific checkpoint."""
        temp_dir = tempfile.mkdtemp()
        manager = CheckpointManager(checkpoint_dir=temp_dir)
        
        try:
            checkpoint_id = manager.create_checkpoint(10, [], {}, {})
            checkpoint_path = os.path.join(temp_dir, f"{checkpoint_id}.json")
            
            # Verify exists
            assert os.path.exists(checkpoint_path)
            
            # Delete
            manager.delete_checkpoint(checkpoint_id)
            
            # Verify deleted
            assert not os.path.exists(checkpoint_path)
        finally:
            shutil.rmtree(temp_dir)
