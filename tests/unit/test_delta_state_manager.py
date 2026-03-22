"""Unit tests for Delta State Manager component."""

import pytest
import os
import tempfile
import shutil
from datetime import datetime, timezone, timedelta
from src.state.delta_state_manager import DeltaStateManager
from src.models.content import RawContent, DistilledIntelligence, Insight
from src.models.brain import MarkdownBrain
from src.models.state import DeltaState


@pytest.fixture
def temp_storage_path():
    """Create a temporary directory for state storage."""
    temp_dir = tempfile.mkdtemp()
    yield temp_dir
    # Cleanup after test
    shutil.rmtree(temp_dir)


@pytest.fixture
def delta_manager(temp_storage_path):
    """Create a DeltaStateManager instance with temp storage."""
    return DeltaStateManager(temp_storage_path)


@pytest.fixture
def sample_raw_content():
    """Create sample raw content."""
    return RawContent(
        content=b"Sample content data for testing",
        source_url="https://example.com/data",
        extraction_timestamp=datetime.now(timezone.utc)
    )


@pytest.fixture
def sample_distilled_content():
    """Create sample distilled intelligence."""
    return DistilledIntelligence(
        layer=1,
        insights=[
            Insight(text="New insight 1", context="Context 1"),
            Insight(text="New insight 2", context="Context 2")
        ],
        raw_size_bytes=1000,
        distilled_size_bytes=100,
        intelligence_density=0.2,
        compression_ratio=10.0
    )


@pytest.fixture
def sample_brain():
    """Create sample markdown brain."""
    from src.models.enums import ProvenanceType, DeduplicationClass
    return MarkdownBrain(
        source_url="https://example.com/source",
        extraction_timestamp=datetime.now(timezone.utc),
        version="1.0",
        confidence_score=85.0,
        provenance_type=ProvenanceType.SYSTEM_VERIFIED,
        deduplication_classification=DeduplicationClass.NET_NEW,
        tenant_id="tenant-123",
        layer=1,
        content_hash="a" * 64,
        markdown_content="# Existing Content\n\n- Existing insight"
    )


class TestDeltaStateManagerInitialization:
    """Test DeltaStateManager initialization."""
    
    def test_init_creates_storage_directory(self, temp_storage_path):
        """Test that initialization creates storage directory."""
        storage_path = os.path.join(temp_storage_path, "new_dir")
        manager = DeltaStateManager(storage_path)
        
        assert os.path.exists(storage_path)
        assert os.path.isdir(storage_path)
    
    def test_init_with_existing_directory(self, temp_storage_path):
        """Test initialization with existing directory."""
        manager = DeltaStateManager(temp_storage_path)
        assert manager.state_storage_path == temp_storage_path


class TestCalculateContentHash:
    """Test calculate_content_hash method with SHA-256."""
    
    def test_calculate_hash_returns_64_char_hex(self, delta_manager, sample_raw_content):
        """Test that SHA-256 hash is 64-character hexadecimal string."""
        content_hash = delta_manager.calculate_content_hash(sample_raw_content)
        
        assert isinstance(content_hash, str)
        assert len(content_hash) == 64
        assert all(c in '0123456789abcdef' for c in content_hash)
    
    def test_calculate_hash_deterministic(self, delta_manager, sample_raw_content):
        """Test that same content produces same hash."""
        hash1 = delta_manager.calculate_content_hash(sample_raw_content)
        hash2 = delta_manager.calculate_content_hash(sample_raw_content)
        
        assert hash1 == hash2
    
    def test_calculate_hash_different_content(self, delta_manager):
        """Test that different content produces different hashes."""
        content1 = RawContent(
            content=b"Content A",
            source_url="https://example.com/a",
            extraction_timestamp=datetime.now(timezone.utc)
        )
        content2 = RawContent(
            content=b"Content B",
            source_url="https://example.com/b",
            extraction_timestamp=datetime.now(timezone.utc)
        )
        
        hash1 = delta_manager.calculate_content_hash(content1)
        hash2 = delta_manager.calculate_content_hash(content2)
        
        assert hash1 != hash2
    
    def test_calculate_hash_uses_sha256(self, delta_manager):
        """Test that SHA-256 algorithm is used (verify known hash)."""
        # Known SHA-256 hash for "test"
        test_content = RawContent(
            content=b"test",
            source_url="https://example.com/test",
            extraction_timestamp=datetime.now(timezone.utc)
        )
        
        expected_hash = "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08"
        actual_hash = delta_manager.calculate_content_hash(test_content)
        
        assert actual_hash == expected_hash
    
    def test_calculate_hash_empty_content(self, delta_manager):
        """Test hash calculation for empty content."""
        empty_content = RawContent(
            content=b"",
            source_url="https://example.com/empty",
            extraction_timestamp=datetime.now(timezone.utc)
        )
        
        content_hash = delta_manager.calculate_content_hash(empty_content)
        
        # SHA-256 of empty string
        expected_hash = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        assert content_hash == expected_hash


class TestStoreAndLoadState:
    """Test store_state and load_state methods."""
    
    def test_store_and_load_state(self, delta_manager):
        """Test storing and loading delta state."""
        source_name = "test_source"
        content_hash = "a" * 64
        timestamp = datetime.now(timezone.utc)
        
        # Store state
        delta_manager.store_state(source_name, content_hash, timestamp)
        
        # Load state
        loaded_state = delta_manager.load_state(source_name)
        
        assert loaded_state is not None
        assert loaded_state.source_name == source_name
        assert loaded_state.last_content_hash == content_hash
        assert abs((loaded_state.last_extraction_timestamp - timestamp).total_seconds()) < 1
    
    def test_load_nonexistent_state(self, delta_manager):
        """Test loading state that doesn't exist."""
        loaded_state = delta_manager.load_state("nonexistent_source")
        assert loaded_state is None
    
    def test_store_overwrites_existing_state(self, delta_manager):
        """Test that storing state overwrites existing state."""
        source_name = "test_source"
        
        # Store initial state
        hash1 = "a" * 64
        timestamp1 = datetime.now(timezone.utc) - timedelta(days=1)
        delta_manager.store_state(source_name, hash1, timestamp1)
        
        # Store updated state
        hash2 = "b" * 64
        timestamp2 = datetime.now(timezone.utc)
        delta_manager.store_state(source_name, hash2, timestamp2)
        
        # Load state
        loaded_state = delta_manager.load_state(source_name)
        
        assert loaded_state.last_content_hash == hash2
        assert abs((loaded_state.last_extraction_timestamp - timestamp2).total_seconds()) < 1
    
    def test_store_state_creates_file(self, delta_manager, temp_storage_path):
        """Test that storing state creates a file."""
        source_name = "test_source"
        content_hash = "a" * 64
        timestamp = datetime.now(timezone.utc)
        
        delta_manager.store_state(source_name, content_hash, timestamp)
        
        state_file = os.path.join(temp_storage_path, "test_source.json")
        assert os.path.exists(state_file)
    
    def test_store_state_sanitizes_filename(self, delta_manager, temp_storage_path):
        """Test that source names with special characters are sanitized."""
        source_name = "source/with:special\\chars"
        content_hash = "a" * 64
        timestamp = datetime.now(timezone.utc)
        
        delta_manager.store_state(source_name, content_hash, timestamp)
        
        # Should create file with sanitized name
        state_file = os.path.join(temp_storage_path, "source_with_special_chars.json")
        assert os.path.exists(state_file)


class TestHasContentChanged:
    """Test has_content_changed method."""
    
    def test_content_changed_no_stored_state(self, delta_manager):
        """Test that content is considered changed when no stored state exists."""
        current_hash = "a" * 64
        has_changed = delta_manager.has_content_changed("new_source", current_hash)
        
        assert has_changed is True
    
    def test_content_changed_hash_differs(self, delta_manager):
        """Test that content is considered changed when hash differs."""
        source_name = "test_source"
        
        # Store initial state
        old_hash = "a" * 64
        delta_manager.store_state(source_name, old_hash, datetime.now(timezone.utc))
        
        # Check with different hash
        new_hash = "b" * 64
        has_changed = delta_manager.has_content_changed(source_name, new_hash)
        
        assert has_changed is True
    
    def test_content_unchanged_hash_same(self, delta_manager):
        """Test that content is considered unchanged when hash is same."""
        source_name = "test_source"
        content_hash = "a" * 64
        
        # Store state
        delta_manager.store_state(source_name, content_hash, datetime.now(timezone.utc))
        
        # Check with same hash
        has_changed = delta_manager.has_content_changed(source_name, content_hash)
        
        assert has_changed is False
    
    def test_sha256_primary_change_detection(self, delta_manager):
        """Test that SHA-256 hash is the primary change-detection mechanism."""
        source_name = "test_source"
        content_hash = "a" * 64
        
        # Store state with old timestamp
        old_timestamp = datetime.now(timezone.utc) - timedelta(days=365)
        delta_manager.store_state(source_name, content_hash, old_timestamp)
        
        # Check with same hash but much later time
        # Should be unchanged because hash is same (hash is primary, not timestamp)
        has_changed = delta_manager.has_content_changed(source_name, content_hash)
        
        assert has_changed is False


class TestMergeDeltaResults:
    """Test merge_delta_results method."""
    
    def test_merge_adds_new_insights(self, delta_manager, sample_brain, sample_distilled_content):
        """Test that merging adds new insights to existing brain."""
        merged_brain = delta_manager.merge_delta_results(sample_brain, sample_distilled_content)
        
        # Should have delta section with new insights
        assert "Delta Update" in merged_brain.markdown_content
        for insight in sample_distilled_content.insights:
            assert insight.text in merged_brain.markdown_content
    
    def test_merge_preserves_existing_content(self, delta_manager, sample_brain, sample_distilled_content):
        """Test that merging preserves existing brain content."""
        merged_brain = delta_manager.merge_delta_results(sample_brain, sample_distilled_content)
        
        # Original content should be preserved
        assert "Existing Content" in merged_brain.markdown_content
        assert "Existing insight" in merged_brain.markdown_content
    
    def test_merge_adds_delta_section(self, delta_manager, sample_brain, sample_distilled_content):
        """Test that merging adds a delta update section."""
        merged_brain = delta_manager.merge_delta_results(sample_brain, sample_distilled_content)
        
        # Should have delta update section
        assert "Delta Update" in merged_brain.markdown_content
    
    def test_merge_includes_new_insights_in_content(self, delta_manager, sample_brain, sample_distilled_content):
        """Test that new insights are included in merged content."""
        merged_brain = delta_manager.merge_delta_results(sample_brain, sample_distilled_content)
        
        # New insights should appear in content
        for insight in sample_distilled_content.insights:
            assert insight.text in merged_brain.markdown_content
    
    def test_merge_preserves_frontmatter(self, delta_manager, sample_brain, sample_distilled_content):
        """Test that merging preserves frontmatter fields."""
        merged_brain = delta_manager.merge_delta_results(sample_brain, sample_distilled_content)
        
        assert merged_brain.source_url == sample_brain.source_url
        assert merged_brain.tenant_id == sample_brain.tenant_id
        assert merged_brain.layer == sample_brain.layer


class TestDeltaExtractionEfficiency:
    """Test delta extraction efficiency (only changed content reprocessed)."""
    
    def test_unchanged_content_detected(self, delta_manager, sample_raw_content):
        """Test that unchanged content is detected via hash comparison."""
        source_name = "test_source"
        
        # Calculate and store initial hash
        initial_hash = delta_manager.calculate_content_hash(sample_raw_content)
        delta_manager.store_state(source_name, initial_hash, datetime.now(timezone.utc))
        
        # Check same content again
        current_hash = delta_manager.calculate_content_hash(sample_raw_content)
        has_changed = delta_manager.has_content_changed(source_name, current_hash)
        
        # Should detect no change
        assert has_changed is False
    
    def test_changed_content_detected(self, delta_manager):
        """Test that changed content is detected via hash comparison."""
        source_name = "test_source"
        
        # Store initial content hash
        initial_content = RawContent(
            content=b"Initial content",
            source_url="https://example.com/data",
            extraction_timestamp=datetime.now(timezone.utc)
        )
        initial_hash = delta_manager.calculate_content_hash(initial_content)
        delta_manager.store_state(source_name, initial_hash, datetime.now(timezone.utc))
        
        # Check with changed content
        changed_content = RawContent(
            content=b"Changed content",
            source_url="https://example.com/data",
            extraction_timestamp=datetime.now(timezone.utc)
        )
        current_hash = delta_manager.calculate_content_hash(changed_content)
        has_changed = delta_manager.has_content_changed(source_name, current_hash)
        
        # Should detect change
        assert has_changed is True


class TestExtractionTimestampRecording:
    """Test extraction timestamp recording."""
    
    def test_timestamp_recorded_on_store(self, delta_manager):
        """Test that extraction timestamp is recorded when storing state."""
        source_name = "test_source"
        content_hash = "a" * 64
        timestamp = datetime.now(timezone.utc)
        
        delta_manager.store_state(source_name, content_hash, timestamp)
        
        loaded_state = delta_manager.load_state(source_name)
        assert loaded_state.last_extraction_timestamp is not None
    
    def test_timestamp_updated_on_reextraction(self, delta_manager):
        """Test that timestamp is updated on re-extraction."""
        source_name = "test_source"
        content_hash = "a" * 64
        
        # Initial extraction
        timestamp1 = datetime.now(timezone.utc) - timedelta(hours=1)
        delta_manager.store_state(source_name, content_hash, timestamp1)
        
        # Re-extraction
        timestamp2 = datetime.now(timezone.utc)
        delta_manager.store_state(source_name, content_hash, timestamp2)
        
        loaded_state = delta_manager.load_state(source_name)
        assert abs((loaded_state.last_extraction_timestamp - timestamp2).total_seconds()) < 1
