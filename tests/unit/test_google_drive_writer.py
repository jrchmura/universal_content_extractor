"""Integration tests for GoogleDriveWriter with mocked Google Drive API v3."""

import pytest
from unittest.mock import Mock, MagicMock, patch
from datetime import datetime, timezone
from src.output.google_drive_writer import GoogleDriveWriter, GoogleDriveWriteError
from src.models.config import OutputDestinationConfig
from src.models.brain import MarkdownBrain
from src.models.enums import WriteMode, ProvenanceType, DeduplicationClass, DestinationType


@pytest.fixture
def mock_drive_service():
    """Create mock Google Drive service."""
    service = Mock()
    service.files = Mock(return_value=Mock())
    return service


@pytest.fixture
def sample_brain():
    """Create sample MarkdownBrain for testing."""
    return MarkdownBrain(
        source_url='https://example.com',
        extraction_timestamp=datetime.now(timezone.utc),
        version='1.0.0',
        confidence_score=90.0,
        provenance_type=ProvenanceType.SYSTEM_VERIFIED,
        deduplication_classification=DeduplicationClass.NET_NEW,
        tenant_id='tenant-123',
        layer=1,
        content_hash='a' * 64,
        markdown_content='# Test Brain\n\nTest content',
        intelligence_density=5.0,
        compression_ratio=10.0
    )


class TestGoogleDriveWriterInitialization:
    """Test GoogleDriveWriter initialization."""
    
    def test_init(self):
        """Test GoogleDriveWriter can be initialized."""
        config = OutputDestinationConfig(
            destination_type=DestinationType.GOOGLE_DRIVE,
            output_path='/brains/L1/tenant-123',
            write_mode=WriteMode.VERSIONED,
            tenant_id='tenant-123',
            credentials_ref='google_creds'
        )
        
        writer = GoogleDriveWriter(config)
        
        assert writer.config == config
        assert writer.service is None  # Not initialized until first write


class TestWriteModeOverwrite:
    """Test OVERWRITE write mode."""
    
    @patch('src.output.google_drive_writer.build')
    def test_overwrite_deletes_then_uploads(self, mock_build, mock_drive_service, sample_brain):
        """Test OVERWRITE mode deletes existing file first, then uploads fresh."""
        config = OutputDestinationConfig(
            destination_type=DestinationType.GOOGLE_DRIVE,
            output_path='/brains',
            write_mode=WriteMode.OVERWRITE,
            tenant_id='tenant-123',
            credentials_ref='creds'
        )
        
        writer = GoogleDriveWriter(config)
        writer.service = mock_drive_service
        
        # Mock file search (existing file found)
        mock_drive_service.files().list().execute.return_value = {'files': [{'id': 'old-file-123'}]}
        
        # Mock file delete
        mock_drive_service.files().delete().execute.return_value = None
        
        # Mock file upload
        mock_drive_service.files().create().execute.return_value = {'id': 'new-file-123'}
        
        file_id = writer._upload_file(sample_brain, 'test.md', 'folder-123')
        
        # Verify result - file was uploaded successfully
        assert file_id == 'new-file-123'
        
        # Verify delete was called (OVERWRITE deletes existing first)
        assert mock_drive_service.files().delete.called
        
        # Verify upload was called
        assert mock_drive_service.files().create.called


class TestWriteModeAppend:
    """Test APPEND write mode."""
    
    @patch('src.output.google_drive_writer.build')
    def test_append_downloads_appends_reuploads(self, mock_build, mock_drive_service, sample_brain):
        """Test APPEND mode downloads existing, appends new content, re-uploads."""
        config = OutputDestinationConfig(
            destination_type=DestinationType.GOOGLE_DRIVE,
            output_path='/brains',
            write_mode=WriteMode.APPEND,
            tenant_id='tenant-123',
            credentials_ref='creds'
        )
        
        writer = GoogleDriveWriter(config)
        writer.service = mock_drive_service
        
        # Mock file search (existing file found)
        mock_drive_service.files().list().execute.return_value = {'files': [{'id': 'existing-file-123'}]}
        
        # Mock file download
        existing_content = b'# Existing Content\n\nOld data'
        mock_drive_service.files().get_media().execute.return_value = existing_content
        
        # Mock file delete
        mock_drive_service.files().delete().execute.return_value = None
        
        # Mock file upload
        mock_drive_service.files().create().execute.return_value = {'id': 'appended-file-123'}
        
        file_id = writer._upload_file(sample_brain, 'test.md', 'folder-123')
        
        # Verify result - file was uploaded successfully
        assert file_id == 'appended-file-123'
        
        # Verify download was called (APPEND downloads existing content)
        assert mock_drive_service.files().get_media.called
        
        # Verify delete was called (to replace with appended version)
        assert mock_drive_service.files().delete.called
        
        # Verify upload was called
        assert mock_drive_service.files().create.called


class TestWriteModeVersioned:
    """Test VERSIONED write mode (DEMO MODE)."""
    
    @patch('src.output.google_drive_writer.build')
    @patch('src.output.google_drive_writer.datetime')
    def test_versioned_adds_timestamp_suffix(self, mock_datetime, mock_build, mock_drive_service, sample_brain):
        """Test VERSIONED mode uploads with timestamp suffix (source_name_YYYYMMDD.md)."""
        # Mock datetime to return fixed date
        mock_now = Mock()
        mock_now.strftime.return_value = '20260321'
        mock_datetime.now.return_value = mock_now
        
        config = OutputDestinationConfig(
            destination_type=DestinationType.GOOGLE_DRIVE,
            output_path='/brains',
            write_mode=WriteMode.VERSIONED,
            tenant_id='tenant-123',
            credentials_ref='creds'
        )
        
        writer = GoogleDriveWriter(config)
        writer.service = mock_drive_service
        
        # Mock file upload
        mock_drive_service.files().create().execute.return_value = {'id': 'versioned-file-123'}
        
        file_id = writer._upload_file(sample_brain, 'source_name.md', 'folder-123')
        
        # Verify upload was called with versioned filename
        call_args = mock_drive_service.files().create.call_args
        file_metadata = call_args[1]['body']
        
        assert file_metadata['name'] == 'source_name_20260321.md'
        assert file_id == 'versioned-file-123'
    
    @patch('src.output.google_drive_writer.build')
    def test_versioned_accumulates_history(self, mock_build, mock_drive_service, sample_brain):
        """Test VERSIONED mode accumulates brain history (Amazon Q demo feature)."""
        config = OutputDestinationConfig(
            destination_type=DestinationType.GOOGLE_DRIVE,
            output_path='/brains',
            write_mode=WriteMode.VERSIONED,
            tenant_id='tenant-123',
            credentials_ref='creds'
        )
        
        writer = GoogleDriveWriter(config)
        writer.service = mock_drive_service
        
        # Mock multiple uploads with different dates
        mock_drive_service.files().create().execute.side_effect = [
            {'id': 'file-day1'},
            {'id': 'file-day2'},
            {'id': 'file-day3'}
        ]
        
        # Upload same brain 3 times (simulating different days)
        file_id_1 = writer._upload_file(sample_brain, 'brain.md', 'folder-123')
        file_id_2 = writer._upload_file(sample_brain, 'brain.md', 'folder-123')
        file_id_3 = writer._upload_file(sample_brain, 'brain.md', 'folder-123')
        
        # Verify all 3 uploads succeeded (history accumulated, not overwritten)
        assert file_id_1 == 'file-day1'
        assert file_id_2 == 'file-day2'
        assert file_id_3 == 'file-day3'
        
        # Verify create was called 3 times (3 separate versioned files)
        assert mock_drive_service.files().create.call_count >= 3


class TestFolderManagement:
    """Test folder creation and hierarchy."""
    
    @patch('src.output.google_drive_writer.build')
    def test_get_or_create_folder_creates_hierarchy(self, mock_build, mock_drive_service):
        """Test _get_or_create_folder creates folder hierarchy."""
        config = OutputDestinationConfig(
            destination_type=DestinationType.GOOGLE_DRIVE,
            output_path='/brains/L1/tenant-123',
            write_mode=WriteMode.VERSIONED,
            tenant_id='tenant-123',
            credentials_ref='creds'
        )
        
        writer = GoogleDriveWriter(config)
        writer.service = mock_drive_service
        
        # Mock folder searches (none exist)
        mock_drive_service.files().list().execute.return_value = {'files': []}
        
        # Mock folder creation
        mock_drive_service.files().create().execute.side_effect = [
            {'id': 'brains-folder'},
            {'id': 'l1-folder'},
            {'id': 'tenant-folder'}
        ]
        
        folder_id = writer._get_or_create_folder('/brains/L1/tenant-123')
        
        # Verify 3 folders were created (brains, L1, tenant-123)
        assert mock_drive_service.files().create.call_count >= 3
        assert folder_id == 'tenant-folder'


class TestErrorHandling:
    """Test error handling."""
    
    def test_unsupported_write_mode_raises_error(self, mock_drive_service, sample_brain):
        """Test unsupported write mode raises GoogleDriveWriteError."""
        config = OutputDestinationConfig(
            destination_type=DestinationType.GOOGLE_DRIVE,
            output_path='/brains',
            write_mode=WriteMode.OVERWRITE,  # Will be changed
            tenant_id='tenant-123',
            credentials_ref='creds'
        )
        
        writer = GoogleDriveWriter(config)
        writer.service = mock_drive_service
        
        # Manually set invalid write mode
        writer.config.write_mode = 'INVALID'
        
        with pytest.raises(GoogleDriveWriteError, match="Unsupported write mode"):
            writer._upload_file(sample_brain, 'test.md', 'folder-123')
