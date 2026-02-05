"""
Pre-AI Structuring Module
Groups and structures content blocks before AI analysis.
"""

from typing import List, Dict, Any


class PreAIProcessor:
    """Structures content blocks for AI analysis."""
    
    def structure_blocks(self, content: Dict[str, Any]) -> Dict[str, Any]:
        """
        Structure blocks with metadata for AI decision support.
        
        Args:
            content: Dictionary with 'text_blocks' and 'images'
            
        Returns:
            Structured content with candidate classifications
        """
        text_blocks = content.get("text_blocks", [])
        
        # Calculate statistics for classification hints
        font_sizes = [block["font_size"] for block in text_blocks]
        avg_font_size = sum(font_sizes) / len(font_sizes) if font_sizes else 12
        max_font_size = max(font_sizes) if font_sizes else 12
        
        # Add candidate hints
        structured_blocks = []
        for block in text_blocks:
            # Top-of-page large font → title candidate
            is_top_of_page = block["bbox"][1] < 100  # Near top of page
            is_large_font = block["font_size"] > avg_font_size * 1.2
            is_bold = block.get("font_weight") == "bold"
            
            candidate_type = None
            if (is_top_of_page and is_large_font) or (is_large_font and is_bold):
                candidate_type = "title_candidate"
            else:
                candidate_type = "body_candidate"
            
            structured_block = {
                **block,
                "candidate_type": candidate_type,
                "is_top_of_page": is_top_of_page,
                "is_large_font": is_large_font,
                "is_bold": is_bold
            }
            structured_blocks.append(structured_block)
        
        return {
            "blocks": structured_blocks,
            "images": content.get("images", []),
            "statistics": {
                "avg_font_size": round(avg_font_size, 2),
                "max_font_size": round(max_font_size, 2),
                "total_blocks": len(structured_blocks)
            }
        }
