"""Unit tests for Confidence Scorer component."""

import pytest
from datetime import datetime, timezone, timedelta
from src.scoring.confidence_scorer import ConfidenceScorer
from src.models.content import DistilledIntelligence, Insight
from src.models.metadata import SourceMetadata, ConfidenceScore
from src.models.enums import ProvenanceType, ReviewStatus, DeduplicationClass


@pytest.fixture
def confidence_scorer():
    """Create a ConfidenceScorer instance."""
    return ConfidenceScorer()


@pytest.fixture
def sample_content():
    """Create sample distilled intelligence content."""
    return DistilledIntelligence(
        layer=1,
        insights=[
            Insight(text="Key insight 1", context="Context for insight 1"),
            Insight(text="Key insight 2", context="Context for insight 2"),
            Insight(text="Key insight 3", context="Context for insight 3")
        ],
        raw_size_bytes=10000,
        distilled_size_bytes=1000,
        intelligence_density=0.3,
        compression_ratio=10.0
    )


@pytest.fixture
def system_verified_metadata():
    """Create system_verified metadata."""
    return SourceMetadata(
        source_url="https://example.com/api/data",
        extraction_timestamp=datetime.now(timezone.utc),
        provenance_type=ProvenanceType.SYSTEM_VERIFIED,
        deduplication_classification=DeduplicationClass.NET_NEW,
        tenant_id="tenant-123",
        content_hash="a" * 64,  # Valid 64-char hex string
        source_authority_score=90.0
    )


@pytest.fixture
def user_asserted_metadata():
    """Create user_asserted metadata."""
    return SourceMetadata(
        source_url="https://example.com/manual-entry",
        extraction_timestamp=datetime.now(timezone.utc),
        provenance_type=ProvenanceType.USER_ASSERTED,
        deduplication_classification=DeduplicationClass.NET_NEW,
        tenant_id="tenant-123",
        content_hash="b" * 64,  # Valid 64-char hex string
        source_authority_score=80.0
    )


class TestConfidenceScorerInitialization:
    """Test ConfidenceScorer initialization."""
    
    def test_init(self):
        """Test ConfidenceScorer can be instantiated."""
        scorer = ConfidenceScorer()
        assert scorer is not None


class TestCalculateConfidence:
    """Test calculate_confidence method."""
    
    def test_calculate_confidence_system_verified(self, confidence_scorer, sample_content, system_verified_metadata):
        """Test confidence calculation for system_verified content."""
        result = confidence_scorer.calculate_confidence(sample_content, system_verified_metadata)
        
        assert isinstance(result, ConfidenceScore)
        assert 0.0 <= result.score <= 100.0
        assert result.provenance_type == ProvenanceType.SYSTEM_VERIFIED
        assert result.cap is None  # No cap for system_verified
        assert result.review_status in [ReviewStatus.AUTONOMOUS, ReviewStatus.HUMAN_REVIEW, ReviewStatus.ESCALATE]
    
    def test_calculate_confidence_user_asserted(self, confidence_scorer, sample_content, user_asserted_metadata):
        """Test confidence calculation for user_asserted content."""
        result = confidence_scorer.calculate_confidence(sample_content, user_asserted_metadata)
        
        assert isinstance(result, ConfidenceScore)
        assert 0.0 <= result.score <= 75.0  # Capped at 75
        assert result.provenance_type == ProvenanceType.USER_ASSERTED
        assert result.cap == 75  # Cap applied
        assert result.review_status in [ReviewStatus.HUMAN_REVIEW, ReviewStatus.ESCALATE]
    
    def test_40_30_20_10_formula_weights(self, confidence_scorer, sample_content, system_verified_metadata):
        """Test that 40/30/20/10 formula weights are applied correctly."""
        result = confidence_scorer.calculate_confidence(sample_content, system_verified_metadata)
        
        # Verify component scores exist
        assert "data_consistency" in result.component_scores
        assert "source_authority" in result.component_scores
        assert "recency" in result.component_scores
        assert "cross_validation" in result.component_scores
        
        # Manually calculate expected score
        expected_score = (
            result.component_scores["data_consistency"] * 0.40 +
            result.component_scores["source_authority"] * 0.30 +
            result.component_scores["recency"] * 0.20 +
            result.component_scores["cross_validation"] * 0.10
        )
        
        assert abs(result.score - expected_score) < 0.01  # Allow small floating point error
    
    def test_user_asserted_75_cap(self, confidence_scorer, user_asserted_metadata):
        """Test that user_asserted content is capped at 75."""
        # Create content that would score > 75 without cap
        high_score_content = DistilledIntelligence(
            layer=1,
            insights=[
                Insight(text="A" * 500, context="Context " * 100) for _ in range(10)
            ],
            raw_size_bytes=100000,
            distilled_size_bytes=10000,
            intelligence_density=1.0,
            compression_ratio=10.0
        )
        
        # Set high source authority to push score above 75
        user_asserted_metadata.source_authority_score = 100.0
        
        result = confidence_scorer.calculate_confidence(high_score_content, user_asserted_metadata)
        
        assert result.score <= 75.0
        assert result.cap == 75
        assert result.provenance_type == ProvenanceType.USER_ASSERTED
    
    def test_system_verified_no_capping(self, confidence_scorer, system_verified_metadata):
        """Test that system_verified content has no capping."""
        # Create content that would score high
        high_score_content = DistilledIntelligence(
            layer=1,
            insights=[
                Insight(text="A" * 500, context="Context " * 100) for _ in range(10)
            ],
            raw_size_bytes=100000,
            distilled_size_bytes=10000,
            intelligence_density=1.0,
            compression_ratio=10.0
        )
        
        # Set high source authority
        system_verified_metadata.source_authority_score = 100.0
        
        result = confidence_scorer.calculate_confidence(high_score_content, system_verified_metadata)
        
        # Score can be > 75 for system_verified
        assert result.cap is None
        assert result.provenance_type == ProvenanceType.SYSTEM_VERIFIED


class TestReviewStatusAssignment:
    """Test review status assignment based on confidence score."""
    
    def test_autonomous_status_at_95(self, confidence_scorer, system_verified_metadata):
        """Test AUTONOMOUS status assigned for score >= 95."""
        # Create content that scores >= 95
        high_score_content = DistilledIntelligence(
            layer=1,
            insights=[
                Insight(text="A" * 500, context="Context " * 100) for _ in range(10)
            ],
            raw_size_bytes=100000,
            distilled_size_bytes=10000,
            intelligence_density=1.0,
            compression_ratio=10.0
        )
        
        system_verified_metadata.source_authority_score = 100.0
        system_verified_metadata.extraction_timestamp = datetime.now(timezone.utc)
        
        result = confidence_scorer.calculate_confidence(high_score_content, system_verified_metadata)
        
        if result.score >= 95:
            assert result.review_status == ReviewStatus.AUTONOMOUS
    
    def test_human_review_status_80_to_94(self, confidence_scorer, system_verified_metadata):
        """Test HUMAN_REVIEW status assigned for score 80-94."""
        # Create content that scores in 80-94 range
        medium_score_content = DistilledIntelligence(
            layer=1,
            insights=[
                Insight(text="Insight " * 50, context="Context") for _ in range(5)
            ],
            raw_size_bytes=50000,
            distilled_size_bytes=5000,
            intelligence_density=0.5,
            compression_ratio=10.0
        )
        
        system_verified_metadata.source_authority_score = 85.0
        system_verified_metadata.extraction_timestamp = datetime.now(timezone.utc) - timedelta(days=30)
        
        result = confidence_scorer.calculate_confidence(medium_score_content, system_verified_metadata)
        
        if 80 <= result.score < 95:
            assert result.review_status == ReviewStatus.HUMAN_REVIEW
    
    def test_escalate_status_below_80(self, confidence_scorer, system_verified_metadata):
        """Test ESCALATE status assigned for score < 80."""
        # Create content that scores < 80
        low_score_content = DistilledIntelligence(
            layer=1,
            insights=[
                Insight(text="Short", context=None)
            ],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=0.1,
            compression_ratio=10.0
        )
        
        system_verified_metadata.source_authority_score=50.0
        system_verified_metadata.extraction_timestamp = datetime.now(timezone.utc) - timedelta(days=300)
        
        result = confidence_scorer.calculate_confidence(low_score_content, system_verified_metadata)
        
        if result.score < 80:
            assert result.review_status == ReviewStatus.ESCALATE
    
    def test_user_asserted_cannot_reach_autonomous(self, confidence_scorer, user_asserted_metadata):
        """Test that user_asserted content cannot reach AUTONOMOUS status due to 75 cap."""
        # Create content that would score > 95 without cap
        high_score_content = DistilledIntelligence(
            layer=1,
            insights=[
                Insight(text="A" * 500, context="Context " * 100) for _ in range(10)
            ],
            raw_size_bytes=100000,
            distilled_size_bytes=10000,
            intelligence_density=1.0,
            compression_ratio=10.0
        )
        
        user_asserted_metadata.source_authority_score = 100.0
        
        result = confidence_scorer.calculate_confidence(high_score_content, user_asserted_metadata)
        
        # Even with perfect scores, user_asserted is capped at 75
        assert result.score <= 75.0
        assert result.review_status != ReviewStatus.AUTONOMOUS


class TestComponentScoreCalculations:
    """Test individual component score calculation methods."""
    
    def test_calculate_data_consistency(self, confidence_scorer, sample_content):
        """Test data consistency calculation."""
        score = confidence_scorer._calculate_data_consistency(sample_content)
        
        assert 0.0 <= score <= 100.0
        assert isinstance(score, float)
    
    def test_calculate_data_consistency_empty_insights(self, confidence_scorer):
        """Test data consistency with no insights."""
        empty_content = DistilledIntelligence(
            layer=1,
            insights=[],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=0.0,
            compression_ratio=10.0
        )
        
        score = confidence_scorer._calculate_data_consistency(empty_content)
        assert score == 0.0
    
    def test_calculate_source_authority(self, confidence_scorer, system_verified_metadata):
        """Test source authority calculation."""
        score = confidence_scorer._calculate_source_authority(system_verified_metadata)
        
        assert score == system_verified_metadata.source_authority_score
        assert 0.0 <= score <= 100.0
    
    def test_calculate_recency_recent_content(self, confidence_scorer, system_verified_metadata):
        """Test recency calculation for recent content."""
        system_verified_metadata.extraction_timestamp = datetime.now(timezone.utc)
        
        score = confidence_scorer._calculate_recency(system_verified_metadata)
        
        assert score >= 99.0  # Very recent should score near 100
    
    def test_calculate_recency_old_content(self, confidence_scorer, system_verified_metadata):
        """Test recency calculation for old content."""
        system_verified_metadata.extraction_timestamp = datetime.now(timezone.utc) - timedelta(days=400)
        
        score = confidence_scorer._calculate_recency(system_verified_metadata)
        
        assert score == 0.0  # Content > 365 days old scores 0
    
    def test_calculate_recency_mid_age_content(self, confidence_scorer, system_verified_metadata):
        """Test recency calculation for mid-age content."""
        system_verified_metadata.extraction_timestamp = datetime.now(timezone.utc) - timedelta(days=182)
        
        score = confidence_scorer._calculate_recency(system_verified_metadata)
        
        assert 40.0 <= score <= 60.0  # ~6 months old should score around 50
    
    def test_calculate_cross_validation(self, confidence_scorer, sample_content):
        """Test cross-validation calculation."""
        score = confidence_scorer._calculate_cross_validation(sample_content)
        
        assert 0.0 <= score <= 100.0
        assert isinstance(score, float)
    
    def test_calculate_cross_validation_empty_insights(self, confidence_scorer):
        """Test cross-validation with no insights."""
        empty_content = DistilledIntelligence(
            layer=1,
            insights=[],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=0.0,
            compression_ratio=10.0
        )
        
        score = confidence_scorer._calculate_cross_validation(empty_content)
        assert score == 0.0


class TestConflictFlagging:
    """Test conflict flagging between system_verified and user_asserted content."""
    
    def test_flag_conflict(self, confidence_scorer):
        """Test conflict flagging preserves both versions."""
        system_content = DistilledIntelligence(
            layer=1,
            insights=[Insight(text="System insight", context="System context")],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=0.1,
            compression_ratio=10.0
        )
        
        user_content = DistilledIntelligence(
            layer=1,
            insights=[Insight(text="User insight", context="User context")],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=0.1,
            compression_ratio=10.0
        )
        
        conflict_report = confidence_scorer.flag_conflict(system_content, user_content)
        
        assert conflict_report["conflict_detected"] is True
        assert conflict_report["system_verified_version"] == system_content
        assert conflict_report["user_asserted_version"] == user_content
        assert conflict_report["resolution_required"] is True
        assert "flagged_at" in conflict_report
    
    def test_flag_conflict_never_overrides_system_verified(self, confidence_scorer):
        """Test that system_verified content is never silently overridden."""
        system_content = DistilledIntelligence(
            layer=1,
            insights=[Insight(text="System insight", context="System context")],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=0.1,
            compression_ratio=10.0
        )
        
        user_content = DistilledIntelligence(
            layer=1,
            insights=[Insight(text="User insight", context="User context")],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=0.1,
            compression_ratio=10.0
        )
        
        conflict_report = confidence_scorer.flag_conflict(system_content, user_content)
        
        # Both versions must be preserved
        assert conflict_report["system_verified_version"] is not None
        assert conflict_report["user_asserted_version"] is not None
        assert conflict_report["resolution_required"] is True


class TestConfidenceScoreBounds:
    """Test confidence score bounds validation."""
    
    def test_score_never_exceeds_100(self, confidence_scorer, system_verified_metadata):
        """Test that confidence score never exceeds 100."""
        # Create content with maximum possible scores
        max_content = DistilledIntelligence(
            layer=1,
            insights=[
                Insight(text="A" * 1000, context="Context " * 200) for _ in range(100)
            ],
            raw_size_bytes=1000000,
            distilled_size_bytes=100000,
            intelligence_density=1.0,
            compression_ratio=10.0
        )
        
        system_verified_metadata.source_authority_score = 100.0
        system_verified_metadata.extraction_timestamp = datetime.now(timezone.utc)
        
        result = confidence_scorer.calculate_confidence(max_content, system_verified_metadata)
        
        assert result.score <= 100.0
    
    def test_score_never_below_0(self, confidence_scorer, system_verified_metadata):
        """Test that confidence score never goes below 0."""
        # Create content with minimum possible scores
        min_content = DistilledIntelligence(
            layer=1,
            insights=[],
            raw_size_bytes=1,
            distilled_size_bytes=1,
            intelligence_density=0.0,
            compression_ratio=1.0
        )
        
        system_verified_metadata.source_authority_score = 0.0
        system_verified_metadata.extraction_timestamp = datetime.now(timezone.utc) - timedelta(days=1000)
        
        result = confidence_scorer.calculate_confidence(min_content, system_verified_metadata)
        
        assert result.score >= 0.0
