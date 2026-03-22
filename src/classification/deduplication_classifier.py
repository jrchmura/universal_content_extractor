"""Deduplication Classifier component."""

from typing import List
from ..models.content import DistilledIntelligence
from ..models.enums import DeduplicationClass


class DeduplicationClassifier:
    """
    Classifies content as NET-NEW, ENRICHED, or DUPLICATE based on semantic similarity.
    
    Classification rules:
    - NET-NEW: Content not seen before (no similar existing content)
    - ENRICHED: Content adds new information to existing content (similarity < 85%)
    - DUPLICATE: Content ≥85% semantically similar to existing content
    """
    
    def __init__(self, similarity_threshold: float = 0.85):
        """
        Initialize deduplication classifier.
        
        Args:
            similarity_threshold: Threshold for duplicate detection (default 0.85 = 85%)
        """
        self.similarity_threshold = similarity_threshold
    
    def classify(self, content: DistilledIntelligence, existing_content: List[DistilledIntelligence]) -> DeduplicationClass:
        """
        Classify content as NET-NEW, ENRICHED, or DUPLICATE.
        
        Args:
            content: New content to classify
            existing_content: List of existing content for comparison
            
        Returns:
            DeduplicationClass enum value
        """
        if not existing_content:
            # No existing content to compare against
            return DeduplicationClass.NET_NEW
        
        # Calculate similarity with all existing content
        max_similarity = 0.0
        for existing in existing_content:
            similarity = self.calculate_semantic_similarity(content, existing)
            max_similarity = max(max_similarity, similarity)
        
        # Classify based on maximum similarity
        if self.is_duplicate(max_similarity):
            return DeduplicationClass.DUPLICATE
        elif max_similarity > 0.0:
            # Has some similarity but not duplicate - adds new information
            return DeduplicationClass.ENRICHED
        else:
            # No similarity found
            return DeduplicationClass.NET_NEW
    
    def calculate_semantic_similarity(self, content1: DistilledIntelligence, content2: DistilledIntelligence) -> float:
        """
        Calculate semantic similarity between two content items.
        
        Uses a simple text-based similarity metric based on insight overlap.
        In production, this would use embeddings or more sophisticated NLP.
        
        Args:
            content1: First content item
            content2: Second content item
            
        Returns:
            Similarity score (0.0 to 1.0)
        """
        # Extract insight texts
        insights1 = set(insight.text.lower() for insight in content1.insights)
        insights2 = set(insight.text.lower() for insight in content2.insights)
        
        if not insights1 or not insights2:
            return 0.0
        
        # Calculate Jaccard similarity (intersection over union)
        intersection = len(insights1 & insights2)
        union = len(insights1 | insights2)
        
        if union == 0:
            return 0.0
        
        return intersection / union
    
    def is_duplicate(self, similarity: float, threshold: float = None) -> bool:
        """
        Determine if content is duplicate based on similarity threshold.
        
        Args:
            similarity: Semantic similarity score (0.0 to 1.0)
            threshold: Similarity threshold (default uses instance threshold = 0.85)
            
        Returns:
            True if duplicate, False otherwise
        """
        if threshold is None:
            threshold = self.similarity_threshold
        
        return similarity >= threshold
