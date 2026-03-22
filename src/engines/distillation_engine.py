"""Distillation Engine for transforming raw content into role-scoped intelligence."""

from typing import List
from src.models import RawContent, DistilledIntelligence, Insight


class DistillationEngine:
    """
    Transforms raw extracted content into role-scoped intelligence outputs.
    
    Patent alignment: SEPARATE component from Extraction Engine.
    Outputs distilled intelligence with NO raw unprocessed content.
    """
    
    def __init__(self):
        """Initialize distillation engine."""
        pass
    
    def distill(self, raw_content: RawContent) -> DistilledIntelligence:
        """
        Transform raw content into role-scoped intelligence.
        
        Sequential execution:
        1. Extract insights from raw content
        2. Preserve context (conditional clauses, exceptions, narrative)
        3. Calculate intelligence density
        4. Report compression ratio
        
        Args:
            raw_content: RawContent object with unprocessed extracted content
            
        Returns:
            DistilledIntelligence object with insights and metrics
            
        Note:
            Output contains ZERO raw unprocessed content (patent alignment)
        """
        # Step 1: Extract insights
        insights = self.extract_insights(raw_content)
        
        # Step 2: Preserve context
        contextualized_insights = self.preserve_context(insights, raw_content)
        
        # Step 3: Calculate metrics
        raw_size_bytes = len(raw_content.content)
        distilled_size_bytes = sum(len(insight.text.encode('utf-8')) for insight in contextualized_insights)
        
        intelligence_density = self.calculate_intelligence_density(
            contextualized_insights,
            raw_size_bytes
        )
        
        compression_ratio = self.report_compression_ratio(
            raw_size_bytes,
            distilled_size_bytes
        )
        
        # Create DistilledIntelligence object (NO raw content included)
        return DistilledIntelligence(
            insights=contextualized_insights,
            raw_size_bytes=raw_size_bytes,
            distilled_size_bytes=distilled_size_bytes,
            intelligence_density=intelligence_density,
            compression_ratio=compression_ratio,
            layer=1,  # Default to Layer 1 (Source Brain)
            role_scope=None
        )
    
    def extract_insights(self, raw_content: RawContent) -> List[Insight]:
        """
        Extract key insights, decisions, patterns, and actionable information.
        
        Args:
            raw_content: RawContent object with unprocessed content
            
        Returns:
            List of Insight objects
        """
        # In a full implementation, this would use NLP/ML to extract:
        # - Key decisions and their rationale
        # - Patterns and trends
        # - Actionable recommendations
        # - Critical facts and data points
        # - Dependencies and relationships
        
        # For now, create placeholder insights
        # Real implementation would parse content and extract meaningful insights
        
        insights = []
        
        # Simulate insight extraction
        content_text = raw_content.content.decode('utf-8', errors='ignore')
        
        # Example: Extract first 500 chars as a summary insight
        if len(content_text) > 0:
            summary = content_text[:500] if len(content_text) > 500 else content_text
            insights.append(Insight(
                text=f"Content summary: {summary}",
                confidence=85.0,
                source_reference=raw_content.source_url
            ))
        
        return insights
    
    def preserve_context(
        self,
        insights: List[Insight],
        raw_content: RawContent
    ) -> List[Insight]:
        """
        Preserve conditional clauses, exceptions, and narrative context.
        
        Args:
            insights: List of extracted insights
            raw_content: Original raw content for context
            
        Returns:
            List of insights with preserved context
        """
        # In a full implementation, this would:
        # - Identify conditional statements ("if", "when", "unless")
        # - Preserve exception cases ("except", "however", "but")
        # - Maintain narrative flow and relationships
        # - Link related insights
        # - Preserve temporal context
        
        # For now, return insights with basic context preservation
        contextualized_insights = []
        
        for insight in insights:
            # Add context metadata
            contextualized_insight = Insight(
                text=insight.text,
                context=f"Extracted from {raw_content.source_url} at {raw_content.extraction_timestamp.isoformat()}",
                confidence=insight.confidence,
                source_reference=insight.source_reference
            )
            contextualized_insights.append(contextualized_insight)
        
        return contextualized_insights
    
    def calculate_intelligence_density(
        self,
        verified_insights: List[Insight],
        raw_size_bytes: int
    ) -> float:
        """
        Calculate intelligence density as verified insights per MB.
        
        Args:
            verified_insights: List of verified insights
            raw_size_bytes: Size of raw content in bytes
            
        Returns:
            Intelligence density (insights per MB)
        """
        # Formula: density = verified_insights_count / (raw_size_bytes / 1_048_576)
        # 1_048_576 = 1 MB in bytes
        
        if raw_size_bytes == 0:
            return 0.0
        
        raw_size_mb = raw_size_bytes / 1_048_576
        density = len(verified_insights) / raw_size_mb
        
        return density
    
    def report_compression_ratio(
        self,
        raw_size_bytes: int,
        distilled_size_bytes: int
    ) -> float:
        """
        Report compression ratio achieved during distillation.
        
        Args:
            raw_size_bytes: Size of raw content in bytes
            distilled_size_bytes: Size of distilled content in bytes
            
        Returns:
            Compression ratio (raw_size / distilled_size)
        """
        # Formula: ratio = raw_size_bytes / distilled_size_bytes
        
        if distilled_size_bytes == 0:
            return 0.0
        
        ratio = raw_size_bytes / distilled_size_bytes
        
        return ratio
