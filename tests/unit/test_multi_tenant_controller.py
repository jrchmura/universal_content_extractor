"""Unit tests for MultiTenantAccessController."""

import pytest
import os
import tempfile
import shutil
from src.access.multi_tenant_controller import (
    MultiTenantAccessController,
    TenantIsolationViolation,
    AccessLevel
)


class TestMultiTenantAccessControllerInitialization:
    """Test MultiTenantAccessController initialization."""
    
    def test_init_with_default_base_path(self):
        """Test initialization with default base path."""
        controller = MultiTenantAccessController()
        assert controller.base_path == '/brains'
    
    def test_init_with_custom_base_path(self):
        """Test initialization with custom base path."""
        controller = MultiTenantAccessController(base_path='/custom/path')
        assert controller.base_path == '/custom/path'
    
    def test_weighted_access_model_constants(self):
        """Test that weighted access model constants are correct."""
        controller = MultiTenantAccessController()
        
        # Patent Alignment: Explicit float weights (90/70/30)
        assert controller.WEIGHTED_ACCESS_MODEL[AccessLevel.PRIMARY] == 0.90
        assert controller.WEIGHTED_ACCESS_MODEL[AccessLevel.RELATED] == 0.70
        assert controller.WEIGHTED_ACCESS_MODEL[AccessLevel.GENERAL] == 0.30


class TestEnforceIsolation:
    """Test tenant isolation enforcement."""
    
    def test_enforce_isolation_same_tenant_allowed(self):
        """Test that same tenant access is allowed."""
        controller = MultiTenantAccessController()
        
        # Should not raise exception
        controller.enforce_isolation('tenant-123', 'tenant-123')
    
    def test_enforce_isolation_different_tenant_denied(self):
        """Test that cross-tenant access is denied."""
        controller = MultiTenantAccessController()
        
        with pytest.raises(TenantIsolationViolation) as exc_info:
            controller.enforce_isolation('tenant-123', 'tenant-456')
        
        assert 'Cross-tenant access denied' in str(exc_info.value)
        assert 'tenant-123' in str(exc_info.value)
        assert 'tenant-456' in str(exc_info.value)


class TestGetStoragePath:
    """Test storage path generation."""
    
    def test_storage_path_fractal_pattern(self):
        """
        CRITICAL PATENT EVIDENCE TEST - Claim 8 fractal hierarchy proof.
        
        This exact string '/brains/L2/tenant-123/sales-role.md' in a passing test
        is the physical proof of the fractal hierarchy pattern.
        """
        controller = MultiTenantAccessController()
        path = controller.get_storage_path("tenant-123", layer=2, resource_name="sales-role")
        
        # PATENT EVIDENCE: This exact assertion proves Claim 8
        assert path == "/brains/L2/tenant-123/sales-role.md"
    
    def test_storage_path_layer_0(self):
        """Test storage path for Layer 0 (raw sources)."""
        controller = MultiTenantAccessController()
        path = controller.get_storage_path("tenant-abc", layer=0, resource_name="api-source")
        
        assert path == "/brains/L0/tenant-abc/api-source.md"
    
    def test_storage_path_layer_1(self):
        """Test storage path for Layer 1 (source brains)."""
        controller = MultiTenantAccessController()
        path = controller.get_storage_path("tenant-xyz", layer=1, resource_name="confluence-docs")
        
        assert path == "/brains/L1/tenant-xyz/confluence-docs.md"
    
    def test_storage_path_layer_3(self):
        """Test storage path for Layer 3 (strategic brains)."""
        controller = MultiTenantAccessController()
        path = controller.get_storage_path("tenant-999", layer=3, resource_name="market-strategy")
        
        assert path == "/brains/L3/tenant-999/market-strategy.md"
    
    def test_storage_path_with_custom_base_path(self):
        """Test storage path with custom base path."""
        controller = MultiTenantAccessController(base_path='/custom')
        path = controller.get_storage_path("tenant-123", layer=1, resource_name="source")
        
        assert path == "/custom/L1/tenant-123/source.md"
    
    def test_storage_path_tenant_segregation(self):
        """Test that different tenants get different paths."""
        controller = MultiTenantAccessController()
        
        path1 = controller.get_storage_path("tenant-A", layer=1, resource_name="data")
        path2 = controller.get_storage_path("tenant-B", layer=1, resource_name="data")
        
        assert path1 != path2
        assert "tenant-A" in path1
        assert "tenant-B" in path2


class TestApplyWeightedAccess:
    """Test 90/70/30 weighted access model."""
    
    def test_apply_weighted_access_primary(self):
        """Test PRIMARY access level (90% weight)."""
        controller = MultiTenantAccessController()
        
        base_score = 100.0
        weighted_score = controller.apply_weighted_access(AccessLevel.PRIMARY, base_score)
        
        # Patent Alignment: Explicit 0.90 weight
        assert weighted_score == 90.0
    
    def test_apply_weighted_access_related(self):
        """Test RELATED access level (70% weight)."""
        controller = MultiTenantAccessController()
        
        base_score = 100.0
        weighted_score = controller.apply_weighted_access(AccessLevel.RELATED, base_score)
        
        # Patent Alignment: Explicit 0.70 weight
        assert weighted_score == 70.0
    
    def test_apply_weighted_access_general(self):
        """Test GENERAL access level (30% weight)."""
        controller = MultiTenantAccessController()
        
        base_score = 100.0
        weighted_score = controller.apply_weighted_access(AccessLevel.GENERAL, base_score)
        
        # Patent Alignment: Explicit 0.30 weight
        assert weighted_score == 30.0
    
    def test_apply_weighted_access_with_fractional_score(self):
        """Test weighted access with fractional base score."""
        controller = MultiTenantAccessController()
        
        base_score = 85.5
        
        primary_score = controller.apply_weighted_access(AccessLevel.PRIMARY, base_score)
        related_score = controller.apply_weighted_access(AccessLevel.RELATED, base_score)
        general_score = controller.apply_weighted_access(AccessLevel.GENERAL, base_score)
        
        assert primary_score == pytest.approx(76.95)  # 85.5 * 0.90
        assert related_score == pytest.approx(59.85)  # 85.5 * 0.70
        assert general_score == pytest.approx(25.65)  # 85.5 * 0.30
    
    def test_weighted_access_ordering(self):
        """Test that PRIMARY > RELATED > GENERAL."""
        controller = MultiTenantAccessController()
        
        base_score = 100.0
        
        primary = controller.apply_weighted_access(AccessLevel.PRIMARY, base_score)
        related = controller.apply_weighted_access(AccessLevel.RELATED, base_score)
        general = controller.apply_weighted_access(AccessLevel.GENERAL, base_score)
        
        assert primary > related > general


class TestHaltOnViolation:
    """Test violation halt behavior."""
    
    def test_halt_on_violation_raises_exception(self):
        """Test that halt_on_violation raises TenantIsolationViolation."""
        controller = MultiTenantAccessController()
        
        # Patent Alignment: No logging-only, no soft fail - raises immediately
        with pytest.raises(TenantIsolationViolation) as exc_info:
            controller.halt_on_violation("Test violation message")
        
        assert "Test violation message" in str(exc_info.value)
    
    def test_halt_on_violation_with_detailed_message(self):
        """Test halt with detailed violation message."""
        controller = MultiTenantAccessController()
        
        message = "Tenant 'A' attempted to access tenant 'B' resource at /brains/L1/B/data.md"
        
        with pytest.raises(TenantIsolationViolation) as exc_info:
            controller.halt_on_violation(message)
        
        assert message in str(exc_info.value)


class TestValidateTenantAccess:
    """Test tenant access validation."""
    
    def test_validate_tenant_access_valid_path(self):
        """Test validation with valid tenant path."""
        controller = MultiTenantAccessController()
        
        resource_path = "/brains/L1/tenant-123/source.md"
        result = controller.validate_tenant_access("tenant-123", resource_path)
        
        assert result is True
    
    def test_validate_tenant_access_invalid_path_raises(self):
        """Test validation with invalid tenant path raises exception."""
        controller = MultiTenantAccessController()
        
        resource_path = "/brains/L1/tenant-456/source.md"
        
        with pytest.raises(TenantIsolationViolation) as exc_info:
            controller.validate_tenant_access("tenant-123", resource_path)
        
        assert "tenant-123" in str(exc_info.value)
        assert "tenant-456" in str(exc_info.value)
    
    def test_validate_tenant_access_malformed_path(self):
        """Test validation with malformed path."""
        controller = MultiTenantAccessController()
        
        # Path too short - should not raise (graceful handling)
        resource_path = "/brains/L1"
        result = controller.validate_tenant_access("tenant-123", resource_path)
        
        assert result is True


class TestGetTenantResources:
    """Test tenant resource listing."""
    
    def setup_method(self):
        """Set up temporary directory for testing."""
        self.temp_dir = tempfile.mkdtemp()
        self.controller = MultiTenantAccessController(base_path=self.temp_dir)
    
    def teardown_method(self):
        """Clean up temporary directory."""
        if os.path.exists(self.temp_dir):
            shutil.rmtree(self.temp_dir)
    
    def test_get_tenant_resources_empty(self):
        """Test getting resources for tenant with no resources."""
        resources = self.controller.get_tenant_resources("tenant-123")
        
        assert resources == []
    
    def test_get_tenant_resources_single_layer(self):
        """Test getting resources for specific layer."""
        # Create test structure
        tenant_id = "tenant-123"
        layer_path = os.path.join(self.temp_dir, "L1", tenant_id)
        os.makedirs(layer_path, exist_ok=True)
        
        # Create test files
        with open(os.path.join(layer_path, "source1.md"), 'w') as f:
            f.write("test")
        with open(os.path.join(layer_path, "source2.md"), 'w') as f:
            f.write("test")
        
        resources = self.controller.get_tenant_resources(tenant_id, layer=1)
        
        assert len(resources) == 2
        assert any("source1.md" in r for r in resources)
        assert any("source2.md" in r for r in resources)
    
    def test_get_tenant_resources_all_layers(self):
        """Test getting resources across all layers."""
        tenant_id = "tenant-456"
        
        # Create resources in multiple layers
        for layer in [0, 1, 2, 3]:
            layer_path = os.path.join(self.temp_dir, f"L{layer}", tenant_id)
            os.makedirs(layer_path, exist_ok=True)
            
            with open(os.path.join(layer_path, f"resource-L{layer}.md"), 'w') as f:
                f.write("test")
        
        resources = self.controller.get_tenant_resources(tenant_id)
        
        assert len(resources) == 4
        assert any("L0" in r for r in resources)
        assert any("L1" in r for r in resources)
        assert any("L2" in r for r in resources)
        assert any("L3" in r for r in resources)
    
    def test_get_tenant_resources_ignores_non_md_files(self):
        """Test that non-.md files are ignored."""
        tenant_id = "tenant-789"
        layer_path = os.path.join(self.temp_dir, "L1", tenant_id)
        os.makedirs(layer_path, exist_ok=True)
        
        # Create .md and non-.md files
        with open(os.path.join(layer_path, "brain.md"), 'w') as f:
            f.write("test")
        with open(os.path.join(layer_path, "data.json"), 'w') as f:
            f.write("{}")
        with open(os.path.join(layer_path, "notes.txt"), 'w') as f:
            f.write("notes")
        
        resources = self.controller.get_tenant_resources(tenant_id, layer=1)
        
        # Only .md file should be included
        assert len(resources) == 1
        assert "brain.md" in resources[0]
