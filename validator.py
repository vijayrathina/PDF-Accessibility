"""
AI Response Validation Module
Validates and normalizes AI classification results.
"""

from typing import List, Dict, Any


class ClassificationValidator:
    """Validates AI classification results."""
    
    def __init__(self, min_confidence: float = 0.7):
        """
        Initialize validator.
        
        Args:
            min_confidence: Minimum confidence threshold
        """
        self.min_confidence = min_confidence
    
    def validate(self, classified_blocks: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Validate and normalize classifications.
        
        Rules:
        - Only one main title per document
        - Highest confidence title wins if multiple
        - Low confidence blocks marked as unverified
        
        Args:
            classified_blocks: List of classified blocks from AI
            
        Returns:
            Validated classifications with metadata
        """
        # Find all title blocks
        title_blocks = [b for b in classified_blocks if b.get("tag") == "title"]
        body_blocks = [b for b in classified_blocks if b.get("tag") == "body"]
        
        # Rule: Only one main title
        if len(title_blocks) > 1:
            # Select highest confidence title
            title_blocks.sort(key=lambda x: x.get("confidence", 0), reverse=True)
            main_title = title_blocks[0]
            
            # Convert other titles to body
            for block in title_blocks[1:]:
                block["tag"] = "body"
                block["original_tag"] = "title"
                block["reason"] = "Multiple titles found, lower confidence converted to body"
                body_blocks.append(block)
            
            title_blocks = [main_title]
        
        # Mark low confidence blocks
        all_blocks = title_blocks + body_blocks
        unverified = []
        
        for block in all_blocks:
            confidence = block.get("confidence", 0)
            if confidence < self.min_confidence:
                block["unverified"] = True
                block["verification_note"] = f"Low confidence ({confidence:.2f} < {self.min_confidence})"
                unverified.append(block)
            else:
                block["unverified"] = False
        
        return {
            "validated_blocks": all_blocks,
            "title_count": len(title_blocks),
            "body_count": len(body_blocks),
            "unverified_count": len(unverified),
            "validation_summary": {
                "total_blocks": len(all_blocks),
                "titles": len(title_blocks),
                "bodies": len(body_blocks),
                "unverified": len(unverified)
            }
        }
