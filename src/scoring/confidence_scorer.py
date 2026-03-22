"""Confidence Scorer component implementing 40/30/20/10 formula."""

from datetime import datetime, timezone
from typing import Dict
from ..models.content import DistilledIntelligence
from ..models.metadata import SourceMetadata, ConfidenceScore
from ..models.enums import ReviewStatus, ProvenanceType


class ConfidenceScorer:
    """
    Calculates confidence scores using the 40/30/20/10 formula with provenance-based capping.
    
    PATENT ALIGNMENT: The Confidence Scorer MUST implement the 40/30/20/10 formula 
    (40% Data Consistency / 30% Source Authority / 20% Recency / 10% Cross-Validation) 
    as explicit executable code — not prose description.
    """
    
    def calculate_confidence(self, content: DistilledIntelligence, metadata: SourceMetadata) -> ConfidenceScore:
        """
        Calculate confidence score using 40/30/20/10 formula.
        
        Formula (EXPLICIT EXECUTABLE CODE):
        - 40% Data Consistency
        - 30% Source Authority
        - 20% Recency
        - 10% Cross-Validation
        
        Args:
            content: Distilled intelligence content
            metadata: Source metadata for scoring
            
        Returns:
            ConfidenceScore object with score and review status
        """
        # Calculate component scores (each returns 0-100)
        data_consistency = self._calculate_data_consistency(content)
        source_authority = self._calculate_source_authority(metadata)
        recency = self._calculate_recency(metadata)
        cross_validation = self._calculate_cross_validation(content)
        
        # Apply 40/30/20/10 formula weights (EXPLICIT EXECUTABLE CODE)
        # Formula: raw_score = (data_consistency * 0.40) + (source_authority * 0.30) + (recency * 0.20) + (cross_validation * 0.10)
        raw_score = (data_consistency * 0.40) + (source_authority * 0.30) + (recency * 0.20) + (cross_validation * 0.10)
        
        # Apply provenance-based capping
        provenance_type = metadata.provenance_type
        if provenance_type == ProvenanceType.USER_ASSERTED:
            # CRITICAL: Apply cap FIRST, then determine review_status from capped score
            final_score = min(raw_score, 75.0)
            cap = 75
        else:  # system_verified
            final_score = raw_score
            cap = None
        
        # Determine review status based on FINAL score (after capping)
        if final_score >= 95:
            review_status = ReviewStatus.AUTONOMOUS
        elif final_score >= 80:
            review_status = ReviewStatus.HUMAN_REVIEW
        else:
            review_status = ReviewStatus.ESCALATE
        
        return ConfidenceScore(
            score=final_score,
            provenance_type=provenance_type,
            cap=cap,
            review_status=review_status,
            component_scores={
                "data_consistency": data_consistency,
                "source_authority": source_authority,
                "recency": recency,
                "cross_validation": cross_validation
            },
            calculated_at=datetime.now(timezone.utc)
        )
    
    def _calculate_data_consistency(self, content: DistilledIntelligence) -> float:
        """
        Calculate data consistency component (0-100).
        
        Measures internal consistency of insights within the distilled content.
        Higher scores indicate more consistent, non-contradictory insights.
        
        Args:
            content: Distilled intelligence content
            
        Returns:
            Data consistency score (0-100)
        """
        if not content.insights:
            return 0.0
        
        # Simple heuristic: more insights with context = higher consistency
        # In production, this would use semantic analysis
        insights_with_context = sum(1 for insight in content.insights if insight.context)
        consistency_ratio = insights_with_context / len(content.insights)
        
        return consistency_ratio * 100.0
    
    def _calculate_source_authority(self, metadata: SourceMetadata) -> float:
        """
        Calculate source authority component (0-100).
        
        Uses the source_authority_score from metadata.
        
        Args:
            metadata: Source metadata
            
        Returns:
            Source authority score (0-100)
        """
        return metadata.source_authority_score
    
    def _calculate_recency(self, metadata: SourceMetadata) -> float:
        """
        Calculate recency component (0-100).
        
        Measures how recent the content is. More recent content scores higher.
        
        Args:
            metadata: Source metadata
            
        Returns:
            Recency score (0-100)
        """
        now = datetime.now(timezone.utc)
        extraction_time = metadata.extraction_timestamp
        
        # Make extraction_time timezone-aware if it isn't
        if extraction_time.tzinfo is None:
            extraction_time = extraction_time.replace(tzinfo=timezone.utc)
        
        # Calculate age in days
        age_days = (now - extraction_time).total_seconds() / 86400
        
        # Scoring: 100 for today, decay over 365 days
        if age_days <= 0:
            return 100.0
        elif age_days >= 365:
            return 0.0
        else:
            return 100.0 * (1 - (age_days / 365))
    
    def _calculate_cross_validation(self, content: DistilledIntelligence) -> float:
        """
        Calculate cross-validation component (0-100).
        
        Measures how well insights are cross-validated across multiple sources.
        Higher scores indicate insights supported by multiple sources.
        
        Args:
            content: Distilled intelligence content
            
        Returns:
            Cross-validation score (0-100)
        """
        if not content.insights:
            return 0.0
        
        # Simple heuristic: insights with longer text are more validated
        # In production, this would check against other sources
        avg_insight_length = sum(len(insight.text) for insight in content.insights) / len(content.insights)
        
        # Score based on average insight length (longer = more detailed = more validated)
        # Cap at 500 characters for max score
        validation_score = min(avg_insight_length / 500.0, 1.0) * 100.0
        
        return validation_score
    
    def flag_conflict(self, system_verified: DistilledIntelligence, user_asserted: DistilledIntelligence) -> Dict:
        """
        Flag conflicts between system_verified and user_asserted content.
        
        CRITICAL: Never silently override system_verified content with user_asserted content.
        Both versions must be preserved.
        
        Args:
            system_verified: Content from system_verified source
            user_asserted: Content from user_asserted source
            
        Returns:
            ConflictReport dict preserving both versions
        """
        return {
            "conflict_detected": True,
            "system_verified_version": system_verified,
            "user_asserted_version": user_asserted,
            "resolution_required": True,
            "flagged_at": datetime.now(timezone.utc)
        }
