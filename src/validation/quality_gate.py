"""Quality Gate component for layer transition validation."""

from typing import Dict, List
from ..models.content import DistilledIntelligence
from ..models.metadata import ConfidenceScore
from ..models.quality import QualityGateResult
from ..models.enums import QualityGateStatus, ReviewStatus


class QualityGate:
    """
    Validates content at layer transitions with PASS/PARTIAL/FAIL status.
    
    Quality gate rules:
    - PASS: confidence_score ≥ threshold AND review_status ≠ ESCALATE
    - PARTIAL: review_status = HUMAN_REVIEW
    - FAIL: confidence_score < threshold OR review_status = ESCALATE
    """
    
    def __init__(self, layer_thresholds: Dict[int, float]):
        """
        Initialize quality gate with confidence thresholds per layer.
        
        Args:
            layer_thresholds: Dict mapping layer number to minimum confidence score
        """
        self.layer_thresholds = layer_thresholds
    
    def validate(self, content: DistilledIntelligence, confidence: ConfidenceScore, target_layer: int) -> QualityGateResult:
        """
        Validate content at layer transition.
        
        Args:
            content: Distilled intelligence content
            confidence: Confidence score for content
            target_layer: Target layer (1, 2, or 3)
            
        Returns:
            QualityGateResult with status PASS, PARTIAL, or FAIL
        """
        threshold = self.layer_thresholds.get(target_layer, 70.0)
        
        # Determine status based on confidence score and review status
        # Check PARTIAL first (HUMAN_REVIEW takes precedence)
        if confidence.review_status == ReviewStatus.HUMAN_REVIEW:
            status = QualityGateStatus.PARTIAL
        elif confidence.score >= threshold and confidence.review_status != ReviewStatus.ESCALATE:
            status = QualityGateStatus.PASS
        else:
            status = QualityGateStatus.FAIL
        
        # Identify flagged items
        flagged_items = self._identify_flagged_items(content, confidence)
        
        from datetime import datetime, timezone
        return QualityGateResult(
            status=status,
            confidence_score=confidence.score,
            threshold=threshold,
            evaluated_at=datetime.now(timezone.utc),
            target_layer=target_layer,
            flagged_items=flagged_items
        )
    
    def quarantine_failed_content(self, content: DistilledIntelligence, result: QualityGateResult) -> str:
        """
        Quarantine content that failed quality gate.
        
        Args:
            content: Failed content
            result: Quality gate result with failure details
            
        Returns:
            Quarantine location identifier
        """
        # In production, this would move content to quarantine storage
        # For now, return a quarantine identifier
        quarantine_id = f"quarantine_{id(content)}_{result.status.value}"
        return quarantine_id
    
    def alert_operator(self, result: QualityGateResult) -> None:
        """
        Alert operator of quality gate failure.
        
        Args:
            result: Quality gate result with failure details
        """
        # In production, this would send alerts via email/Slack/PagerDuty
        # For now, log the alert
        if result.status == QualityGateStatus.FAIL:
            print(f"ALERT: Quality gate FAILED - Score: {result.confidence_score}, Threshold: {result.threshold}")
        elif result.status == QualityGateStatus.PARTIAL:
            print(f"ALERT: Quality gate PARTIAL - Human review required")
    
    def _identify_flagged_items(self, content: DistilledIntelligence, confidence: ConfidenceScore) -> List[str]:
        """
        Identify items requiring human review.
        
        Args:
            content: Distilled intelligence content
            confidence: Confidence score
            
        Returns:
            List of flagged item descriptions
        """
        flagged = []
        
        # Flag items based on review status
        if confidence.review_status == ReviewStatus.ESCALATE:
            flagged.append(f"Low confidence score: {confidence.score}")
        
        if confidence.review_status == ReviewStatus.HUMAN_REVIEW:
            flagged.append(f"Requires human review: score {confidence.score}")
        
        # Flag insights with low confidence
        for i, insight in enumerate(content.insights):
            if insight.confidence < 50.0:
                flagged.append(f"Insight {i}: Low confidence ({insight.confidence})")
        
        return flagged
