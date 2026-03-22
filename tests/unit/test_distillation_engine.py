"""Unit tests for DistillationEngine."""

import pytest
from datetime import datetime
from src.engines import DistillationEngine
from src.models import RawContent, DistilledIntelligence, Insight


@pytest.fixture
def sample_raw_content():
    """Sample RawContent object."""
    content = b"This is sample raw content with important information. " * 100
    return RawContent(
        content=content,
        source_url="https://example.com/data",
        extraction_timestamp=datetime.now(),
        metadata={"content_type": "text/plain"}
    )


@pytest.fixture
def sample_insights():
    """Sample insights list."""
    return [
        Insight(
            text="Key decision: Implement feature X",
            confidence=95.0,
            source_reference="https://example.com/data"
        ),
        Insight(
            text="Pattern identified: Users prefer option Y",
            confidence=88.0,
            source_reference="https://example.com/data"
        ),
    ]


class TestDistillationEngineInitialization:
    """Test DistillationEngine initialization."""
    
    def test_init(self):
        """Test initialization."""
        engine = DistillationEngine()
        
        assert engine is not None


class TestDistillMethod:
    """Test distill() method."""
    
    def test_distill_sequential_execution(self, sample_raw_content):
        """Test that distill() executes steps sequentially."""
        engine = DistillationEngine()
        
        result = engine.distill(sample_raw_content)
        
        # Verify result is DistilledIntelligence
        assert isinstance(result, DistilledIntelligence)
        
        # Verify insights were extracted
        assert len(result.insights) > 0
        
        # Verify metrics were calculated
        assert result.intelligence_density > 0
        assert result.compression_ratio > 0
    
    def test_distill_no_raw_content_in_output(self, sample_raw_content):
        """Test that distilled output contains NO raw unprocessed content."""
        engine = DistillationEngine()
        
        result = engine.distill(sample_raw_content)
        
        # CRITICAL: Verify NO raw content in output (Property 8)
        # DistilledIntelligence should not have a 'content' field with raw bytes
        assert not hasattr(result, 'content')
        
        # Verify insights don't contain raw content
        for insight in result.insights:
            # Insights should be processed, not raw
            assert insight.text != sample_raw_content.content.decode('utf-8')
    
    def test_distill_returns_distilled_intelligence(self, sample_raw_content):
        """Test that distill() returns DistilledIntelligence object."""
        engine = DistillationEngine()
        
        result = engine.distill(sample_raw_content)
        
        assert isinstance(result, DistilledIntelligence)
        assert hasattr(result, 'insights')
        assert hasattr(result, 'intelligence_density')
        assert hasattr(result, 'compression_ratio')
        assert hasattr(result, 'layer')
        assert hasattr(result, 'raw_size_bytes')
        assert hasattr(result, 'distilled_size_bytes')


class TestExtractInsights:
    """Test extract_insights() method."""
    
    def test_extract_insights_from_raw_content(self, sample_raw_content):
        """Test insight extraction from raw content."""
        engine = DistillationEngine()
        
        insights = engine.extract_insights(sample_raw_content)
        
        # Verify insights were extracted
        assert isinstance(insights, list)
        assert len(insights) > 0
        
        # Verify insights are Insight objects
        for insight in insights:
            assert isinstance(insight, Insight)
            assert hasattr(insight, 'text')
            assert hasattr(insight, 'confidence')
            assert hasattr(insight, 'source_reference')
    
    def test_extract_insights_types(self, sample_raw_content):
        """Test that extracted insights have valid text."""
        engine = DistillationEngine()
        
        insights = engine.extract_insights(sample_raw_content)
        
        # Verify insight text is strings
        for insight in insights:
            assert isinstance(insight.text, str)
            assert len(insight.text) > 0
    
    def test_extract_insights_empty_content(self):
        """Test insight extraction from empty content."""
        engine = DistillationEngine()
        
        empty_content = RawContent(
            content=b"",
            source_url="https://example.com/empty",
            extraction_timestamp=datetime.now(),
            metadata={}
        )
        
        insights = engine.extract_insights(empty_content)
        
        # Should return empty list for empty content
        assert isinstance(insights, list)
        assert len(insights) == 0


class TestPreserveContext:
    """Test preserve_context() method."""
    
    def test_preserve_context_adds_metadata(self, sample_insights, sample_raw_content):
        """Test that preserve_context() adds context metadata."""
        engine = DistillationEngine()
        
        contextualized = engine.preserve_context(sample_insights, sample_raw_content)
        
        # Verify context was preserved
        assert len(contextualized) == len(sample_insights)
        
        # Verify context metadata was added
        for insight in contextualized:
            assert hasattr(insight, 'context')
            assert insight.context is not None
            assert isinstance(insight.context, str)
    
    def test_preserve_context_maintains_insights(self, sample_insights, sample_raw_content):
        """Test that preserve_context() maintains original insights."""
        engine = DistillationEngine()
        
        contextualized = engine.preserve_context(sample_insights, sample_raw_content)
        
        # Verify insights are maintained
        assert len(contextualized) == len(sample_insights)
        
        for i, insight in enumerate(contextualized):
            assert insight.text == sample_insights[i].text
            assert insight.confidence == sample_insights[i].confidence


class TestCalculateIntelligenceDensity:
    """Test calculate_intelligence_density() method."""
    
    def test_intelligence_density_formula(self, sample_insights):
        """Test intelligence density calculation formula."""
        engine = DistillationEngine()
        
        raw_size_bytes = 1_048_576  # 1 MB
        
        # Formula: density = len(verified_insights) / (raw_size_bytes / 1_048_576)
        density = engine.calculate_intelligence_density(sample_insights, raw_size_bytes)
        
        # Expected: 2 insights / 1 MB = 2.0
        assert density == 2.0
    
    def test_intelligence_density_multiple_mb(self, sample_insights):
        """Test intelligence density with multiple MB."""
        engine = DistillationEngine()
        
        raw_size_bytes = 10_485_760  # 10 MB
        
        density = engine.calculate_intelligence_density(sample_insights, raw_size_bytes)
        
        # Expected: 2 insights / 10 MB = 0.2
        assert density == 0.2
    
    def test_intelligence_density_zero_size(self, sample_insights):
        """Test intelligence density with zero size."""
        engine = DistillationEngine()
        
        density = engine.calculate_intelligence_density(sample_insights, 0)
        
        # Should return 0.0 for zero size
        assert density == 0.0
    
    def test_intelligence_density_no_insights(self):
        """Test intelligence density with no insights."""
        engine = DistillationEngine()
        
        density = engine.calculate_intelligence_density([], 1_048_576)
        
        # Expected: 0 insights / 1 MB = 0.0
        assert density == 0.0


class TestReportCompressionRatio:
    """Test report_compression_ratio() method."""
    
    def test_compression_ratio_formula(self):
        """Test compression ratio calculation formula."""
        engine = DistillationEngine()
        
        raw_size_bytes = 100_000_000  # 100 MB
        distilled_size_bytes = 5_000_000  # 5 MB
        
        # Formula: ratio = raw_size_bytes / distilled_size_bytes
        ratio = engine.report_compression_ratio(raw_size_bytes, distilled_size_bytes)
        
        # Expected: 100 MB / 5 MB = 20.0
        assert ratio == 20.0
    
    def test_compression_ratio_no_compression(self):
        """Test compression ratio with no compression."""
        engine = DistillationEngine()
        
        raw_size_bytes = 1_000_000
        distilled_size_bytes = 1_000_000
        
        ratio = engine.report_compression_ratio(raw_size_bytes, distilled_size_bytes)
        
        # Expected: 1.0 (no compression)
        assert ratio == 1.0
    
    def test_compression_ratio_zero_distilled_size(self):
        """Test compression ratio with zero distilled size."""
        engine = DistillationEngine()
        
        ratio = engine.report_compression_ratio(1_000_000, 0)
        
        # Should return 0.0 for zero distilled size
        assert ratio == 0.0
    
    def test_compression_ratio_high_compression(self):
        """Test compression ratio with high compression."""
        engine = DistillationEngine()
        
        raw_size_bytes = 100_000_000  # 100 MB
        distilled_size_bytes = 1_000_000  # 1 MB
        
        ratio = engine.report_compression_ratio(raw_size_bytes, distilled_size_bytes)
        
        # Expected: 100.0 (100:1 compression)
        assert ratio == 100.0


class TestContextPreservation:
    """Test context preservation during distillation."""
    
    def test_conditional_clauses_preserved(self, sample_raw_content):
        """Test that conditional clauses are preserved."""
        engine = DistillationEngine()
        
        result = engine.distill(sample_raw_content)
        
        # Verify insights have context
        for insight in result.insights:
            assert hasattr(insight, 'context')
    
    def test_narrative_context_preserved(self, sample_raw_content):
        """Test that narrative context is preserved."""
        engine = DistillationEngine()
        
        result = engine.distill(sample_raw_content)
        
        # Verify insights have context
        for insight in result.insights:
            assert hasattr(insight, 'context')
            assert insight.context is not None


class TestNoRawContentInOutput:
    """Test that NO raw content appears in distilled output (Property 8)."""
    
    def test_distilled_intelligence_has_no_raw_content_field(self, sample_raw_content):
        """Test that DistilledIntelligence has no raw content field."""
        engine = DistillationEngine()
        
        result = engine.distill(sample_raw_content)
        
        # Verify NO 'content' field with raw bytes
        assert not hasattr(result, 'content')
    
    def test_insights_contain_no_raw_bytes(self, sample_raw_content):
        """Test that insights don't contain raw bytes."""
        engine = DistillationEngine()
        
        result = engine.distill(sample_raw_content)
        
        # Verify insights are strings, not bytes
        for insight in result.insights:
            assert isinstance(insight.text, str)
            assert not isinstance(insight.text, bytes)
    
    def test_raw_content_not_in_distilled_output(self, sample_raw_content):
        """Test that raw content bytes don't appear in distilled output."""
        engine = DistillationEngine()
        
        result = engine.distill(sample_raw_content)
        
        # Convert result to string representation
        result_str = str(result)
        raw_content_str = sample_raw_content.content.decode('utf-8', errors='ignore')
        
        # Verify raw content is not directly copied
        # (Some overlap is expected in summaries, but not full raw content)
        assert len(result.insights) > 0  # Has insights
        
        # Verify insights are distilled, not raw dumps
        for insight in result.insights:
            # Insight should be shorter than raw content (distilled)
            assert len(insight.text) < len(raw_content_str)
