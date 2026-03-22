"""Unit tests for Quality Gate component."""

import pytest
from datetime import datetime, timezone
from src.validation.quality_gate import QualityGate
from src.models.content import DistilledIntelligence, Insight
from src.models.metadata import ConfidenceScore
from src.models.quality import QualityGateResult
from src.models.enums import QualityGateStatus, ReviewStatus, ProvenanceType


@pytest.fixture
def quality_gate():
    """Create a QualityGate instance with default thresholds."""
    return QualityGate(layer_thresholds={1: 70.0, 2: 80.0, 3: 90.0})


@pytest.fixture
def sample_content():
    """Create sample distilled intelligence content."""
    return DistilledIntelligence(
        layer=1,
        insights=[
            Insight(text="Insight 1", context="Context 1", confidence=85.0),
            Insight(text="Insight 2", context="Context 2", confidence=90.0),
            Insight(text="Insight 3", context="Context 3", confidence=80.0)
        ],
        raw_size_bytes=10000,
        distilled_size_bytes=1000,
        intelligence_density=0.3,
        compression_ratio=10.0
    )


@pytest.fixture
def high_confidence_score():
    """Create high confidence score (AUTONOMOUS)."""
    return ConfidenceScore(
        score=95.0,
        provenance_type=ProvenanceType.SYSTEM_VERIFIED,
        review_status=ReviewStatus.AUTONOMOUS,
        component_scores={
            "data_consistency": 40.0,
            "source_authority": 30.0,
            "recency": 20.0,
            "cross_validation": 5.0
        },
        calculated_at=datetime.now(timezone.utc),
        cap=None
    )


@pytest.fixture
def medium_confidence_score():
    """Create medium confidence score (HUMAN_REVIEW)."""
    return ConfidenceScore(
        score=85.0,
        provenance_type=ProvenanceType.SYSTEM_VERIFIED,
        review_status=ReviewStatus.HUMAN_REVIEW,
        component_scores={
            "data_consistency": 35.0,
            "source_authority": 28.0,
            "recency": 17.0,
            "cross_validation": 5.0
        },
        calculated_at=datetime.now(timezone.utc),
        cap=None
    )


@pytest.fixture
def low_confidence_score():
    """Create low confidence score (ESCALATE)."""
    return ConfidenceScore(
        score=65.0,
        provenance_type=ProvenanceType.SYSTEM_VERIFIED,
        review_status=ReviewStatus.ESCALATE,
        component_scores={
            "data_consistency": 28.0,
            "source_authority": 20.0,
            "recency": 12.0,
            "cross_validation": 5.0
        },
        calculated_at=datetime.now(timezone.utc),
        cap=None
    )


class TestQualityGateInitialization:
    """Test QualityGate initialization."""
    
    def test_init_with_thresholds(self):
        """Test initialization with custom thresholds."""
        thresholds = {1: 70.0, 2: 80.0, 3: 90.0}
        gate = QualityGate(thresholds)
        assert gate.layer_thresholds == thresholds
    
    def test_init_empty_thresholds(self):
        """Test initialization with empty thresholds."""
        gate = QualityGate({})
        assert gate.layer_thresholds == {}


class TestValidate:
    """Test validate method."""
    
    def test_validate_pass_status(self, quality_gate, sample_content, high_confidence_score):
        """Test PASS status for content meeting threshold."""
        result = quality_gate.validate(sample_content, high_confidence_score, target_layer=1)
        
        assert result.status == QualityGateStatus.PASS
        assert result.confidence_score == 95.0
        assert result.threshold == 70.0
    
    def test_validate_partial_status(self, quality_gate, sample_content, medium_confidence_score):
        """Test PARTIAL status for content with HUMAN_REVIEW."""
        result = quality_gate.validate(sample_content, medium_confidence_score, target_layer=1)
        
        assert result.status == QualityGateStatus.PARTIAL
        assert result.confidence_score == 85.0
    
    def test_validate_fail_status_low_score(self, quality_gate, sample_content, low_confidence_score):
        """Test FAIL status for content below threshold."""
        result = quality_gate.validate(sample_content, low_confidence_score, target_layer=1)
        
        assert result.status == QualityGateStatus.FAIL
        assert result.confidence_score == 65.0
        assert result.threshold == 70.0
    
    def test_validate_fail_status_escalate(self, quality_gate, sample_content):
        """Test FAIL status for content with ESCALATE review status."""
        escalate_score = ConfidenceScore(
            score=75.0,  # Above threshold but ESCALATE
            provenance_type=ProvenanceType.SYSTEM_VERIFIED,
            review_status=ReviewStatus.ESCALATE,
            component_scores={
                "data_consistency": 32.0,
                "source_authority": 22.0,
                "recency": 15.0,
                "cross_validation": 6.0
            },
            calculated_at=datetime.now(timezone.utc),
            cap=None
        )
        
        result = quality_gate.validate(sample_content, escalate_score, target_layer=1)
        
        assert result.status == QualityGateStatus.FAIL
    
    def test_validate_uses_layer_threshold(self, quality_gate, sample_content):
        """Test that validate uses correct threshold for each layer."""
        score_75 = ConfidenceScore(
            score=75.0,
            provenance_type=ProvenanceType.SYSTEM_VERIFIED,
            review_status=ReviewStatus.AUTONOMOUS,
            component_scores={
                "data_consistency": 32.0,
                "source_authority": 22.0,
                "recency": 15.0,
                "cross_validation": 6.0
            },
            calculated_at=datetime.now(timezone.utc),
            cap=None
        )
        
        # Layer 1 threshold is 70 - should PASS
        result_l1 = quality_gate.validate(sample_content, score_75, target_layer=1)
        assert result_l1.status == QualityGateStatus.PASS
        
        # Layer 2 threshold is 80 - should FAIL
        result_l2 = quality_gate.validate(sample_content, score_75, target_layer=2)
        assert result_l2.status == QualityGateStatus.FAIL
    
    def test_validate_default_threshold(self, sample_content, high_confidence_score):
        """Test that validate uses default threshold when layer not in dict."""
        gate = QualityGate({})
        result = gate.validate(sample_content, high_confidence_score, target_layer=1)
        
        # Default threshold is 70.0
        assert result.threshold == 70.0
    
    def test_validate_returns_quality_gate_result(self, quality_gate, sample_content, high_confidence_score):
        """Test that validate returns QualityGateResult object."""
        result = quality_gate.validate(sample_content, high_confidence_score, target_layer=1)
        
        assert isinstance(result, QualityGateResult)
        assert hasattr(result, 'status')
        assert hasattr(result, 'confidence_score')
        assert hasattr(result, 'threshold')
        assert hasattr(result, 'flagged_items')


class TestQuarantineFailedContent:
    """Test quarantine_failed_content method."""
    
    def test_quarantine_returns_identifier(self, quality_gate, sample_content, low_confidence_score):
        """Test that quarantine returns a quarantine identifier."""
        result = quality_gate.validate(sample_content, low_confidence_score, target_layer=1)
        quarantine_id = quality_gate.quarantine_failed_content(sample_content, result)
        
        assert isinstance(quarantine_id, str)
        assert "quarantine" in quarantine_id
        assert result.status.value in quarantine_id
    
    def test_quarantine_different_content_different_ids(self, quality_gate, low_confidence_score):
        """Test that different content gets different quarantine IDs."""
        content1 = DistilledIntelligence(
            layer=1,
            insights=[Insight(text="Content 1", context="Context")],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=0.1,
            compression_ratio=10.0
        )
        content2 = DistilledIntelligence(
            layer=1,
            insights=[Insight(text="Content 2", context="Context")],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=0.1,
            compression_ratio=10.0
        )
        
        result = quality_gate.validate(content1, low_confidence_score, target_layer=1)
        
        id1 = quality_gate.quarantine_failed_content(content1, result)
        id2 = quality_gate.quarantine_failed_content(content2, result)
        
        assert id1 != id2


class TestAlertOperator:
    """Test alert_operator method."""
    
    def test_alert_on_fail(self, quality_gate, sample_content, low_confidence_score, capsys):
        """Test that alert is triggered on FAIL status."""
        result = quality_gate.validate(sample_content, low_confidence_score, target_layer=1)
        quality_gate.alert_operator(result)
        
        captured = capsys.readouterr()
        assert "ALERT" in captured.out
        assert "FAILED" in captured.out
    
    def test_alert_on_partial(self, quality_gate, sample_content, medium_confidence_score, capsys):
        """Test that alert is triggered on PARTIAL status."""
        result = quality_gate.validate(sample_content, medium_confidence_score, target_layer=1)
        quality_gate.alert_operator(result)
        
        captured = capsys.readouterr()
        assert "ALERT" in captured.out
        assert "PARTIAL" in captured.out
    
    def test_no_alert_on_pass(self, quality_gate, sample_content, high_confidence_score, capsys):
        """Test that no alert is triggered on PASS status."""
        result = quality_gate.validate(sample_content, high_confidence_score, target_layer=1)
        quality_gate.alert_operator(result)
        
        captured = capsys.readouterr()
        # PASS status should not trigger alert
        assert captured.out == ""


class TestIdentifyFlaggedItems:
    """Test _identify_flagged_items method."""
    
    def test_flagged_items_escalate_status(self, quality_gate, sample_content, low_confidence_score):
        """Test that ESCALATE status is flagged."""
        result = quality_gate.validate(sample_content, low_confidence_score, target_layer=1)
        
        assert len(result.flagged_items) > 0
        assert any("Low confidence score" in item for item in result.flagged_items)
    
    def test_flagged_items_human_review_status(self, quality_gate, sample_content, medium_confidence_score):
        """Test that HUMAN_REVIEW status is flagged."""
        result = quality_gate.validate(sample_content, medium_confidence_score, target_layer=1)
        
        assert len(result.flagged_items) > 0
        assert any("human review" in item for item in result.flagged_items)
    
    def test_flagged_items_low_insight_confidence(self, quality_gate, low_confidence_score):
        """Test that insights with low confidence are flagged."""
        content_with_low_insight = DistilledIntelligence(
            layer=1,
            insights=[
                Insight(text="Low confidence insight", context="Context", confidence=30.0)
            ],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=0.1,
            compression_ratio=10.0
        )
        
        result = quality_gate.validate(content_with_low_insight, low_confidence_score, target_layer=1)
        
        assert any("Insight" in item and "Low confidence" in item for item in result.flagged_items)
    
    def test_no_flagged_items_pass_status(self, quality_gate, sample_content, high_confidence_score):
        """Test that PASS status has no flagged items."""
        result = quality_gate.validate(sample_content, high_confidence_score, target_layer=1)
        
        # High confidence with AUTONOMOUS status should have no flags
        assert len(result.flagged_items) == 0


class TestQualityGateStatusAssignment:
    """Test quality gate status assignment rules."""
    
    def test_pass_requires_score_above_threshold_and_not_escalate(self, quality_gate, sample_content):
        """Test PASS requires score ≥ threshold AND review_status ≠ ESCALATE."""
        pass_score = ConfidenceScore(
            score=95.0,
            provenance_type=ProvenanceType.SYSTEM_VERIFIED,
            review_status=ReviewStatus.AUTONOMOUS,
            component_scores={
                "data_consistency": 40.0,
                "source_authority": 30.0,
                "recency": 20.0,
                "cross_validation": 5.0
            },
            calculated_at=datetime.now(timezone.utc),
            cap=None
        )
        
        result = quality_gate.validate(sample_content, pass_score, target_layer=1)
        assert result.status == QualityGateStatus.PASS
    
    def test_partial_for_human_review(self, quality_gate, sample_content, medium_confidence_score):
        """Test PARTIAL status for HUMAN_REVIEW review status."""
        result = quality_gate.validate(sample_content, medium_confidence_score, target_layer=1)
        assert result.status == QualityGateStatus.PARTIAL
    
    def test_fail_for_score_below_threshold(self, quality_gate, sample_content, low_confidence_score):
        """Test FAIL status for score < threshold."""
        result = quality_gate.validate(sample_content, low_confidence_score, target_layer=1)
        assert result.status == QualityGateStatus.FAIL
    
    def test_fail_for_escalate_status(self, quality_gate, sample_content):
        """Test FAIL status for ESCALATE review status."""
        escalate_score = ConfidenceScore(
            score=95.0,  # High score but ESCALATE
            provenance_type=ProvenanceType.SYSTEM_VERIFIED,
            review_status=ReviewStatus.ESCALATE,
            component_scores={
                "data_consistency": 40.0,
                "source_authority": 30.0,
                "recency": 20.0,
                "cross_validation": 5.0
            },
            calculated_at=datetime.now(timezone.utc),
            cap=None
        )
        
        result = quality_gate.validate(sample_content, escalate_score, target_layer=1)
        assert result.status == QualityGateStatus.FAIL


class TestQualityGateFailureHandling:
    """Test quality gate failure handling."""
    
    def test_failed_content_can_be_quarantined(self, quality_gate, sample_content, low_confidence_score):
        """Test that failed content can be quarantined."""
        result = quality_gate.validate(sample_content, low_confidence_score, target_layer=1)
        
        if result.status == QualityGateStatus.FAIL:
            quarantine_id = quality_gate.quarantine_failed_content(sample_content, result)
            assert quarantine_id is not None
    
    def test_failed_content_triggers_alert(self, quality_gate, sample_content, low_confidence_score, capsys):
        """Test that failed content triggers operator alert."""
        result = quality_gate.validate(sample_content, low_confidence_score, target_layer=1)
        
        if result.status == QualityGateStatus.FAIL:
            quality_gate.alert_operator(result)
            captured = capsys.readouterr()
            assert "ALERT" in captured.out
