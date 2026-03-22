"""Unit tests for OutputDestinationConnector."""

import pytest
from datetime import datetime, timezone
from src.output.destination_connector import OutputDestinationConnector
from src.models.config import OutputDestinationConfig
from src.models.brain import MarkdownBrain
from src.models.enums import DestinationType, WriteMode, ProvenanceType, DeduplicationClass


class TestOutputDestinationConnectorInitialization:
    """Test OutputDestinationConnector initialization."""
    
    def test_init_with_google_drive(self):
        """Test initialization with Google Drive destination."""
        config = OutputDestinationConfig(
            destination_type=DestinationType.GOOGLE_DRIVE,
            output_path='/brains/L1/tenant-123',
            write_mode=WriteMode.VERSIONED,
            tenant_id='tenant-123',
            credentials_ref='google_creds'
        )
        
        connector = OutputDestinationConnector(config)
        
        assert connector.config == config
        assert connector.writer is not None
    
    def test_init_with_s3(self):
        """Test initialization with S3 destination."""
        config = OutputDestinationConfig(
            destination_type=DestinationType.S3,
            output_path='/brains/L1/tenant-123',
            write_mode=WriteMode.OVERWRITE,
            tenant_id='tenant-123'
        )
        
        connector = OutputDestinationConnector(config)
        
        assert connector.config == config
        assert connector.writer is not None


class TestInitWriter:
    """Test _init_writer() method."""
    
    def test_init_writer_google_drive(self):
        """Test _init_writer instantiates GoogleDriveWriter."""
        config = OutputDestinationConfig(
            destination_type=DestinationType.GOOGLE_DRIVE,
            output_path='/brains',
            write_mode=WriteMode.VERSIONED,
            tenant_id='tenant-123',
            credentials_ref='creds'
        )
        
        connector = OutputDestinationConnector(config)
        
        from src.output.google_drive_writer import GoogleDriveWriter
        assert isinstance(connector.writer, GoogleDriveWriter)
    
    def test_init_writer_s3(self):
        """Test _init_writer instantiates S3Writer."""
        config = OutputDestinationConfig(
            destination_type=DestinationType.S3,
            output_path='/brains',
            write_mode=WriteMode.OVERWRITE,
            tenant_id='tenant-123'
        )
        
        connector = OutputDestinationConnector(config)
        
        from src.output.s3_writer import S3Writer
        assert isinstance(connector.writer, S3Writer)
    
    def test_init_writer_sharepoint(self):
        """Test _init_writer instantiates SharePointWriter."""
        config = OutputDestinationConfig(
            destination_type=DestinationType.SHAREPOINT,
            output_path='/brains',
            write_mode=WriteMode.APPEND,
            tenant_id='tenant-123',
            credentials_ref='creds'
        )
        
        connector = OutputDestinationConnector(config)
        
        from src.output.sharepoint_writer import SharePointWriter
        assert isinstance(connector.writer, SharePointWriter)
    
    def test_init_writer_all_destinations(self):
        """Test _init_writer supports all 8 destination types."""
        destinations = [
            DestinationType.GOOGLE_DRIVE,
            DestinationType.S3,
            DestinationType.SHAREPOINT,
            DestinationType.ONEDRIVE,
            DestinationType.CONFLUENCE,
            DestinationType.AMAZON_Q,
            DestinationType.IDC,
            DestinationType.WEBCRAWLER
        ]
        
        for dest_type in destinations:
            config = OutputDestinationConfig(
                destination_type=dest_type,
                output_path='/brains',
                write_mode=WriteMode.VERSIONED,
                tenant_id='tenant-123',
                credentials_ref='creds' if dest_type != DestinationType.S3 else None
            )
            
            connector = OutputDestinationConnector(config)
            assert connector.writer is not None
