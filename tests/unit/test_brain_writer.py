"""Unit tests for BrainWriter component."""

import pytest
from datetime import datetime, timezone
import yaml
from src.output.brain_writer import BrainWriter
from src.models.content import DistilledIntelligence, Insight
from src.models.metadata import ConfidenceScore
from src.models.enums import ProvenanceType, ReviewStatus, DeduplicationClass
from src.models.brain import MarkdownBrain


def create_confidence_score(score, provenance_type, review_status, cap=None):
    """Helper to create ConfidenceScore with required fields."""
    return ConfidenceScore(
        score=score,
        provenance_type=provenance_type,
        cap=cap,
        review_status=review_status,
        component_scores={
            'data_consistency': 90.0,
            'source_authority': 85.0,
            'recency': 80.0,
            'cross_validation': 75.0
        },
        calculated_at=datetime.now(timezone.utc)
    )


class TestBrainWriterInitialization:
    """Test BrainWriter initialization."""
    
    def test_init(self):
        """Test BrainWriter can be initialized."""
        writer = BrainWriter()
        assert writer is not None


class TestFormatBrain:
    """Test format_brain() method."""
    
    def test_format_brain_returns_markdown_brain(self):
        """Test format_brain returns MarkdownBrain object."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[Insight(text="Test insight", confidence=95.0)],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=5.2,
            compression_ratio=10.0,
            layer=1
        )
        
        confidence = create_confidence_score(
            score=85.0,
            provenance_type=ProvenanceType.SYSTEM_VERIFIED,
            review_status=ReviewStatus.HUMAN_REVIEW
        )
        
        metadata = {
            'source_url': 'https://example.com',
            'extraction_timestamp': datetime.now(timezone.utc),
            'tenant_id': 'tenant-123',
            'content_hash': 'a' * 64,
            'deduplication_classification': DeduplicationClass.NET_NEW
        }
        
        result = writer.format_brain(content, confidence, metadata)
        
        assert isinstance(result, MarkdownBrain)
        assert result.source_url == 'https://example.com'
        assert result.tenant_id == 'tenant-123'
        assert result.layer == 1
        assert result.confidence_score == 85.0
    
    def test_format_brain_includes_frontmatter(self):
        """Test format_brain includes YAML frontmatter."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[],
            raw_size_bytes=500,
            distilled_size_bytes=50,
            intelligence_density=3.0,
            compression_ratio=10.0,
            layer=2
        )
        
        confidence = create_confidence_score(
            score=90.0,
            provenance_type=ProvenanceType.SYSTEM_VERIFIED,
            review_status=ReviewStatus.AUTONOMOUS
        )
        
        metadata = {
            'source_url': 'https://test.com',
            'extraction_timestamp': datetime.now(timezone.utc),
            'tenant_id': 'tenant-456',
            'content_hash': 'a' * 64,
            'deduplication_classification': DeduplicationClass.ENRICHED
        }
        
        result = writer.format_brain(content, confidence, metadata)
        
        # Use to_markdown() to get frontmatter
        full_markdown = result.to_markdown()
        assert full_markdown.startswith('---\n')
        assert 'source_url: https://test.com' in full_markdown
    
    def test_format_brain_includes_markdown_content(self):
        """Test format_brain includes formatted markdown content."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[Insight(text="Insight 1", confidence=90.0)],
            raw_size_bytes=2000,
            distilled_size_bytes=200,
            intelligence_density=7.5,
            compression_ratio=10.0,
            layer=3
        )
        
        confidence = create_confidence_score(
            score=75.0,
            provenance_type=ProvenanceType.USER_ASSERTED,
            review_status=ReviewStatus.HUMAN_REVIEW,
            cap=75
        )
        
        metadata = {
            'source_url': 'https://example.com',
            'extraction_timestamp': datetime.now(timezone.utc),
            'tenant_id': 'tenant-789',
            'content_hash': 'b' * 64,
            'deduplication_classification': DeduplicationClass.DUPLICATE
        }
        
        result = writer.format_brain(content, confidence, metadata)
        
        assert '# Insights' in result.markdown_content
        assert 'Insight 1' in result.markdown_content
        assert '# Metrics' in result.markdown_content


class TestGenerateFrontmatter:
    """Test generate_frontmatter() method."""
    
    def test_frontmatter_has_yaml_delimiters(self):
        """Test frontmatter is wrapped in --- delimiters."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[],
            raw_size_bytes=100,
            distilled_size_bytes=10,
            intelligence_density=5.0,
            compression_ratio=10.0,
            layer=1
        )
        
        confidence = create_confidence_score(
            score=85.0,
            provenance_type=ProvenanceType.SYSTEM_VERIFIED,
            review_status=ReviewStatus.AUTONOMOUS
        )
        
        metadata = {
            'source_url': 'https://example.com',
            'extraction_timestamp': datetime.now(timezone.utc),
            'tenant_id': 'tenant-123',
            'content_hash': 'f' * 64,
            'deduplication_classification': DeduplicationClass.NET_NEW
        }
        
        frontmatter = writer.generate_frontmatter(content, confidence, metadata)
        
        assert frontmatter.startswith('---\n')
        assert frontmatter.endswith('---\n')
    
    def test_frontmatter_includes_all_required_fields(self):
        """Test frontmatter includes all required fields."""
        writer = BrainWriter()
        
        timestamp = datetime(2024, 1, 15, 10, 30, 0, tzinfo=timezone.utc)
        content = DistilledIntelligence(
            insights=[],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=6.8,
            compression_ratio=10.0,
            layer=2
        )
        
        confidence = create_confidence_score(
            score=92.5,
            provenance_type=ProvenanceType.SYSTEM_VERIFIED,
            review_status=ReviewStatus.AUTONOMOUS
        )
        
        metadata = {
            'source_url': 'https://example.com/data',
            'extraction_timestamp': timestamp,
            'author': 'Test Author',
            'version': '2.0.0',
            'tenant_id': 'tenant-abc',
            'content_hash': 'e' * 64,
            'deduplication_classification': DeduplicationClass.ENRICHED
        }
        
        frontmatter = writer.generate_frontmatter(content, confidence, metadata)
        
        # Parse YAML to verify fields
        yaml_content = frontmatter.strip('---\n')
        data = yaml.safe_load(yaml_content)
        
        assert data['source_url'] == 'https://example.com/data'
        assert data['extraction_timestamp'] == timestamp.isoformat()
        assert data['author'] == 'Test Author'
        assert data['version'] == '2.0.0'
        assert data['confidence_score'] == 92.5
        assert data['provenance_type'] == 'system_verified'
        assert data['deduplication_classification'] == 'ENRICHED'
        assert data['tenant_id'] == 'tenant-abc'
        assert data['layer'] == 2
        assert data['content_hash'] == 'e' * 64
        assert data['intelligence_density'] == 6.8
        assert data['compression_ratio'] == 10.0
    
    def test_frontmatter_uses_default_values(self):
        """Test frontmatter uses default values when metadata missing."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[],
            raw_size_bytes=500,
            distilled_size_bytes=50,
            intelligence_density=4.0,
            compression_ratio=10.0,
            layer=1
        )
        
        confidence = create_confidence_score(
            score=75.0,
            provenance_type=ProvenanceType.USER_ASSERTED,
            review_status=ReviewStatus.HUMAN_REVIEW,
            cap=75
        )
        
        metadata = {}  # Empty metadata
        
        frontmatter = writer.generate_frontmatter(content, confidence, metadata)
        
        yaml_content = frontmatter.strip('---\n')
        data = yaml.safe_load(yaml_content)
        
        assert data['source_url'] == ''
        assert data['author'] == 'Universal Content Extractor'
        assert data['version'] == '1.0.0'
        assert data['tenant_id'] == ''
        assert data['layer'] == 1
        assert data['content_hash'] == ''
        assert data['intelligence_density'] == 4.0
        assert data['compression_ratio'] == 10.0
    
    def test_frontmatter_includes_provenance_type(self):
        """Test frontmatter includes provenance_type field."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[],
            raw_size_bytes=200,
            distilled_size_bytes=20,
            intelligence_density=3.0,
            compression_ratio=10.0,
            layer=1
        )
        
        confidence = create_confidence_score(
            score=70.0,
            provenance_type=ProvenanceType.USER_ASSERTED,
            review_status=ReviewStatus.ESCALATE,
            cap=75
        )
        
        metadata = {
            'extraction_timestamp': datetime.now(timezone.utc),
            'deduplication_classification': DeduplicationClass.DUPLICATE
        }
        
        frontmatter = writer.generate_frontmatter(content, confidence, metadata)
        
        assert 'provenance_type: user_asserted' in frontmatter


class TestFormatMarkdownContent:
    """Test format_markdown_content() method."""
    
    def test_format_includes_insights(self):
        """Test markdown format includes insights section."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[
                Insight(text="First insight", confidence=90.0),
                Insight(text="Second insight", confidence=85.0)
            ],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=5.0,
            compression_ratio=10.0,
            layer=1
        )
        
        markdown = writer.format_markdown_content(content)
        
        assert '# Insights' in markdown
        assert '## Insight 1' in markdown
        assert 'First insight' in markdown
        assert 'Confidence: 90.0%' in markdown
        assert '## Insight 2' in markdown
        assert 'Second insight' in markdown
        assert 'Confidence: 85.0%' in markdown
    
    def test_format_includes_metrics(self):
        """Test markdown format includes metrics section."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[],
            raw_size_bytes=2000,
            distilled_size_bytes=200,
            intelligence_density=7.5,
            compression_ratio=10.0,
            layer=1
        )
        
        markdown = writer.format_markdown_content(content)
        
        assert '# Metrics' in markdown
        assert '**Intelligence Density:** 7.50 insights/MB' in markdown
        assert '**Compression Ratio:** 10.00x' in markdown
        assert '**Raw Size:** 2000 bytes' in markdown
        assert '**Distilled Size:** 200 bytes' in markdown
    
    def test_format_handles_empty_content(self):
        """Test markdown format handles empty content gracefully."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[],
            raw_size_bytes=100,
            distilled_size_bytes=10,
            intelligence_density=0.0,
            compression_ratio=10.0,
            layer=1
        )
        
        markdown = writer.format_markdown_content(content)
        
        # Should not crash, returns minimal content
        assert isinstance(markdown, str)
        assert '# Metrics' in markdown
    
    def test_format_insight_with_context(self):
        """Test markdown format handles insights with context."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[
                Insight(text="Insight with context", confidence=90.0, context="This is conditional")
            ],
            raw_size_bytes=500,
            distilled_size_bytes=50,
            intelligence_density=3.0,
            compression_ratio=10.0,
            layer=1
        )
        
        markdown = writer.format_markdown_content(content)
        
        assert 'Insight with context' in markdown
        assert 'Context:** This is conditional' in markdown
    
    def test_format_role_scope_for_layer_2(self):
        """Test markdown format includes role scope for Layer 2/3."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[Insight(text="Test", confidence=90.0)],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=5.0,
            compression_ratio=10.0,
            layer=2,
            role_scope="Engineering Manager"
        )
        
        markdown = writer.format_markdown_content(content)
        
        assert '# Engineering Manager' in markdown


class TestMarkdownFormatCompliance:
    """Test .md format compliance."""
    
    def test_output_is_valid_markdown(self):
        """Test output is valid markdown format."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[Insight(text="Test insight", confidence=90.0)],
            raw_size_bytes=1000,
            distilled_size_bytes=100,
            intelligence_density=5.0,
            compression_ratio=10.0,
            layer=1
        )
        
        confidence = create_confidence_score(
            score=85.0,
            provenance_type=ProvenanceType.SYSTEM_VERIFIED,
            review_status=ReviewStatus.AUTONOMOUS
        )
        
        metadata = {
            'source_url': 'https://example.com',
            'extraction_timestamp': datetime.now(timezone.utc),
            'tenant_id': 'tenant-123',
            'content_hash': 'c' * 64,
            'deduplication_classification': DeduplicationClass.NET_NEW
        }
        
        brain = writer.format_brain(content, confidence, metadata)
        
        # Verify markdown structure
        full_markdown = brain.to_markdown()
        assert full_markdown.startswith('---\n')
        assert '# Insights' in brain.markdown_content or '# Metrics' in brain.markdown_content
    
    def test_brain_output_is_md_format_only(self):
        """Test brain output is .md format only (patent alignment)."""
        writer = BrainWriter()
        
        content = DistilledIntelligence(
            insights=[],
            raw_size_bytes=100,
            distilled_size_bytes=10,
            intelligence_density=1.0,
            compression_ratio=10.0,
            layer=1
        )
        
        confidence = create_confidence_score(
            score=90.0,
            provenance_type=ProvenanceType.SYSTEM_VERIFIED,
            review_status=ReviewStatus.AUTONOMOUS
        )
        
        metadata = {
            'extraction_timestamp': datetime.now(timezone.utc),
            'content_hash': 'd' * 64,
            'deduplication_classification': DeduplicationClass.NET_NEW
        }
        
        brain = writer.format_brain(content, confidence, metadata)
        
        # Verify it's markdown format (YAML frontmatter + markdown content)
        assert isinstance(brain, MarkdownBrain)
        full_markdown = brain.to_markdown()
        assert full_markdown.startswith('---\n')
        # NOT JSON, NOT XML, NOT database records (patent alignment)
        assert not full_markdown.startswith('{')
        assert not full_markdown.startswith('<')
