"""Multi-Tenant Access Controller with 90/70/30 weighted model."""

import os
from typing import Dict, Any, List
from enum import Enum


class AccessLevel(Enum):
    """Access level classification for weighted access model."""
    PRIMARY = "primary"      # 90% weight
    RELATED = "related"      # 70% weight
    GENERAL = "general"      # 30% weight


class TenantIsolationViolation(Exception):
    """Exception raised when tenant isolation is violated."""
    pass


class MultiTenantAccessController:
    """
    Multi-tenant access controller enforcing strict data separation.
    
    Implements 90/70/30 graduated weighted access model:
    - Primary sources: 0.90 weight
    - Related sources: 0.70 weight
    - General sources: 0.30 weight
    
    Patent Evidence: Claim 8 fractal hierarchy proof via storage path pattern.
    """
    
    # Patent Alignment: 90/70/30 graduated weighted access model (explicit floats)
    WEIGHTED_ACCESS_MODEL = {
        AccessLevel.PRIMARY: 0.90,
        AccessLevel.RELATED: 0.70,
        AccessLevel.GENERAL: 0.30
    }
    
    def __init__(self, base_path: str = '/brains'):
        """
        Initialize multi-tenant access controller.
        
        Args:
            base_path: Base path for brain storage (default: /brains)
        """
        self.base_path = base_path
    
    def enforce_isolation(self, tenant_id: str, requested_tenant_id: str) -> None:
        """
        Enforce strict data separation by tenant_id.
        
        Args:
            tenant_id: Current tenant identifier
            requested_tenant_id: Requested tenant identifier for access
            
        Raises:
            TenantIsolationViolation: If cross-tenant access is attempted
        """
        if tenant_id != requested_tenant_id:
            self.halt_on_violation(
                f"Cross-tenant access denied: tenant '{tenant_id}' "
                f"attempted to access tenant '{requested_tenant_id}' data"
            )
    
    def get_storage_path(self, tenant_id: str, layer: int, resource_name: str) -> str:
        """
        Generate tenant-segregated storage path.
        
        PATENT EVIDENCE: This exact path pattern is proof of Claim 8 fractal hierarchy.
        Pattern: /brains/L{layer}/{tenant_id}/{name}.md
        
        Args:
            tenant_id: Tenant identifier
            layer: Layer number (0, 1, 2, or 3)
            resource_name: Resource name (source/role/strategy name)
            
        Returns:
            Storage path: /brains/L{layer}/{tenant_id}/{name}.md
        """
        # CRITICAL: This exact pattern is patent evidence for Claim 8
        return f"{self.base_path}/L{layer}/{tenant_id}/{resource_name}.md"
    
    def apply_weighted_access(
        self,
        access_level: AccessLevel,
        base_score: float
    ) -> float:
        """
        Apply 90/70/30 graduated weighted access model.
        
        Patent Alignment: Explicit float weights (not binary RBAC/ABAC).
        
        Args:
            access_level: Access level classification (PRIMARY, RELATED, GENERAL)
            base_score: Base confidence score before weighting
            
        Returns:
            Weighted score after applying access level multiplier
        """
        weight = self.WEIGHTED_ACCESS_MODEL[access_level]
        return base_score * weight
    
    def halt_on_violation(self, message: str) -> None:
        """
        Immediately halt processing on tenant isolation violation.
        
        Patent Alignment: No logging-only fallback, no soft fail.
        Raises exception immediately.
        
        Args:
            message: Violation description
            
        Raises:
            TenantIsolationViolation: Always raised on violation
        """
        raise TenantIsolationViolation(message)
    
    def validate_tenant_access(
        self,
        tenant_id: str,
        resource_path: str
    ) -> bool:
        """
        Validate that resource path belongs to tenant.
        
        Args:
            tenant_id: Tenant identifier
            resource_path: Resource path to validate
            
        Returns:
            True if path belongs to tenant
            
        Raises:
            TenantIsolationViolation: If path does not belong to tenant
        """
        # Extract tenant_id from path pattern: /brains/L{layer}/{tenant_id}/{name}.md
        path_parts = resource_path.split('/')
        
        # Expected format: ['', 'brains', 'L{layer}', '{tenant_id}', '{name}.md']
        if len(path_parts) >= 4:
            path_tenant_id = path_parts[3]
            if path_tenant_id != tenant_id:
                self.halt_on_violation(
                    f"Tenant '{tenant_id}' attempted to access resource "
                    f"belonging to tenant '{path_tenant_id}': {resource_path}"
                )
        
        return True
    
    def get_tenant_resources(
        self,
        tenant_id: str,
        layer: int = None
    ) -> List[str]:
        """
        Get list of resource paths for a tenant.
        
        Args:
            tenant_id: Tenant identifier
            layer: Optional layer filter (0, 1, 2, or 3)
            
        Returns:
            List of resource paths belonging to tenant
        """
        resources = []
        
        if layer is not None:
            # Get resources for specific layer
            layer_path = os.path.join(self.base_path, f"L{layer}", tenant_id)
            if os.path.exists(layer_path):
                for filename in os.listdir(layer_path):
                    if filename.endswith('.md'):
                        resources.append(
                            self.get_storage_path(tenant_id, layer, filename[:-3])
                        )
        else:
            # Get resources across all layers
            for layer_num in [0, 1, 2, 3]:
                layer_path = os.path.join(self.base_path, f"L{layer_num}", tenant_id)
                if os.path.exists(layer_path):
                    for filename in os.listdir(layer_path):
                        if filename.endswith('.md'):
                            resources.append(
                                self.get_storage_path(tenant_id, layer_num, filename[:-3])
                            )
        
        return resources

    def weight_sources_for_synthesis(
        self,
        primary_brains: List[Any],    # 0.90 weight - same tenant, same domain
        related_brains: List[Any],    # 0.70 weight - same tenant, related domain
        general_brains: List[Any]     # 0.30 weight - cross-tenant approved
    ) -> List[tuple]:
        """
        Weight brain sources for Layer 2/3 synthesis using 90/70/30 model.
        
        Patent Alignment: Explicit 0.90/0.70/0.30 float weights for graduated access.
        
        Args:
            primary_brains: Primary sources (same tenant, same domain) - 0.90 weight
            related_brains: Related sources (same tenant, related domain) - 0.70 weight
            general_brains: General sources (cross-tenant approved) - 0.30 weight
            
        Returns:
            List of (brain, weight) tuples for weighted distillation
        """
        weighted = []
        
        # Apply PRIMARY weight (0.90)
        for brain in primary_brains:
            weighted.append((brain, 0.90))
        
        # Apply RELATED weight (0.70)
        for brain in related_brains:
            weighted.append((brain, 0.70))
        
        # Apply GENERAL weight (0.30)
        for brain in general_brains:
            weighted.append((brain, 0.30))
        
        return weighted
