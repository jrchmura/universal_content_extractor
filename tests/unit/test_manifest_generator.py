"""Unit tests for ManifestGenerator."""

import pytest
import json
import os
import tempfile
from datetime import datetime
from src.output.manifest_generator import ManifestGenerator


class TestManifestGeneratorInitialization:
    """Test ManifestGenerator initialization."""
    
    def test_init_with_default_base_path(self):
        """Test initialization with default base path."""
        generator = ManifestGenerator()
        assert generator.base_path == '/brains'
    
    def test_init_with_custom_base_path(self):
        """Test initialization with custom base path."""
        generator = ManifestGenerator(base_path='/custom/path')
        assert generator.base_path == '/custom/path'


class TestGenerateManifest:
    """Test generate_manifest() method."""
    
    def test_generate_manifest_with_entries(self):
        """Test generating manifest with brain entries."""
        generator = ManifestGenerator()
        
        brain_entries = [
            {
                'layer': 1,
                'name': 'source1',
                'file_path': '/brains/L1/tenant-123/source1.md',
                'content_hash': 'a' * 64,
                'extraction_timestamp': '2024-01-15T10:30:00Z'
            },
            {
                'layer': 2,
                'name': 'role1',
                'file_path': '/brains/L2/tenant-123/role1.md',
                'content_hash': 'b' * 64,
                'extraction_timestamp': '2024-01-15T11:00:00Z'
            }
        ]
        
        manifest = generator.generate_manifest('tenant-123', brain_entries)
        
        assert manifest['tenant_id'] == 'tenant-123'
        assert manifest['brain_count'] == 2
        assert len(manifest['entries']) == 2
        assert 'generated_at' in manifest
    
    def test_generate_manifest_empty_entries(self):
        """Test generating manifest with no entries."""
        generator = ManifestGenerator()
        
        manifest = generator.generate_manifest('tenant-456', [])
        
        assert manifest['tenant_id'] == 'tenant-456'
        assert manifest['brain_count'] == 0
        assert manifest['entries'] == []


class TestUpdateManifest:
    """Test update_manifest() method."""
    
    def test_update_manifest_creates_new(self):
        """Test update_manifest creates new manifest if none exists."""
        with tempfile.TemporaryDirectory() as tmpdir:
            generator = ManifestGenerator(base_path=tmpdir)
            
            brain_metadata = {
                'layer': 1,
                'name': 'source1',
                'file_path': f'{tmpdir}/L1/tenant-123/source1.md',
                'content_hash': 'a' * 64,
                'extraction_timestamp': '2024-01-15T10:30:00Z'
            }
            
            manifest = generator.update_manifest('tenant-123', brain_metadata)
            
            assert manifest['tenant_id'] == 'tenant-123'
            assert manifest['brain_count'] == 1
            assert len(manifest['entries']) == 1
            assert manifest['entries'][0] == brain_metadata
    
    def test_update_manifest_appends_to_existing(self):
        """Test update_manifest appends to existing manifest."""
        with tempfile.TemporaryDirectory() as tmpdir:
            generator = ManifestGenerator(base_path=tmpdir)
            
            # Create initial manifest
            brain1 = {
                'layer': 1,
                'name': 'source1',
                'file_path': f'{tmpdir}/L1/tenant-123/source1.md',
                'content_hash': 'a' * 64,
                'extraction_timestamp': '2024-01-15T10:30:00Z'
            }
            
            manifest1 = generator.update_manifest('tenant-123', brain1)
            assert manifest1['brain_count'] == 1
            
            # Add second brain
            brain2 = {
                'layer': 2,
                'name': 'role1',
                'file_path': f'{tmpdir}/L2/tenant-123/role1.md',
                'content_hash': 'b' * 64,
                'extraction_timestamp': '2024-01-15T11:00:00Z'
            }
            
            manifest2 = generator.update_manifest('tenant-123', brain2)
            
            assert manifest2['brain_count'] == 2
            assert len(manifest2['entries']) == 2
            assert manifest2['entries'][0] == brain1
            assert manifest2['entries'][1] == brain2
            assert 'updated_at' in manifest2


class TestGetManifestPath:
    """Test get_manifest_path() method."""
    
    def test_get_manifest_path_format(self):
        """Test manifest path format is /brains/{tenant_id}/manifest.json."""
        generator = ManifestGenerator()
        
        path = generator.get_manifest_path('tenant-123')
        
        # Normalize path separators for Windows
        expected = os.path.join('/brains', 'tenant-123', 'manifest.json')
        assert path == expected
    
    def test_get_manifest_path_not_in_layer_folders(self):
        """Test manifest is NOT inside /L1/, /L2/, /L3/ folders."""
        generator = ManifestGenerator()
        
        path = generator.get_manifest_path('tenant-456')
        
        # Verify path does NOT contain /L1/, /L2/, or /L3/
        assert '/L1/' not in path
        assert '/L2/' not in path
        assert '/L3/' not in path
        
        # Verify it's at tenant root level
        assert path.endswith(os.path.join('tenant-456', 'manifest.json'))


class TestLoadManifest:
    """Test load_manifest() method."""
    
    def test_load_manifest_existing(self):
        """Test loading existing manifest."""
        with tempfile.TemporaryDirectory() as tmpdir:
            generator = ManifestGenerator(base_path=tmpdir)
            
            # Create manifest
            brain_metadata = {
                'layer': 1,
                'name': 'source1',
                'file_path': f'{tmpdir}/L1/tenant-123/source1.md',
                'content_hash': 'a' * 64,
                'extraction_timestamp': '2024-01-15T10:30:00Z'
            }
            
            generator.update_manifest('tenant-123', brain_metadata)
            
            # Load manifest
            loaded = generator.load_manifest('tenant-123')
            
            assert loaded is not None
            assert loaded['tenant_id'] == 'tenant-123'
            assert loaded['brain_count'] == 1
    
    def test_load_manifest_nonexistent(self):
        """Test loading nonexistent manifest returns None."""
        with tempfile.TemporaryDirectory() as tmpdir:
            generator = ManifestGenerator(base_path=tmpdir)
            
            loaded = generator.load_manifest('nonexistent-tenant')
            
            assert loaded is None


class TestManifestStructure:
    """Test manifest structure and completeness."""
    
    def test_manifest_tracks_all_required_fields(self):
        """Test manifest tracks layer, name, file_path, content_hash, extraction_timestamp."""
        generator = ManifestGenerator()
        
        brain_entry = {
            'layer': 1,
            'name': 'source1',
            'file_path': '/brains/L1/tenant-123/source1.md',
            'content_hash': 'a' * 64,
            'extraction_timestamp': '2024-01-15T10:30:00Z'
        }
        
        manifest = generator.generate_manifest('tenant-123', [brain_entry])
        
        entry = manifest['entries'][0]
        assert 'layer' in entry
        assert 'name' in entry
        assert 'file_path' in entry
        assert 'content_hash' in entry
        assert 'extraction_timestamp' in entry
