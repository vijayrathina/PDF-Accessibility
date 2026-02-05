"""
PDF Content Extraction Module
Extracts text and images with metadata from PDF documents.
"""

import fitz  # PyMuPDF
from typing import List, Dict, Any
from PIL import Image
import io


class PDFExtractor:
    """Extracts text blocks and images from PDF with metadata."""
    
    def __init__(self):
        self.block_counter = 0
    
    def extract_content(self, pdf_path: str) -> Dict[str, Any]:
        """
        Extract all content from PDF.
        
        Args:
            pdf_path: Path to input PDF file
            
        Returns:
            Dictionary with 'text_blocks' and 'images' lists
        """
        doc = fitz.open(pdf_path)
        text_blocks = []
        images = []
        
        total_pages = len(doc)
        
        for page_num in range(total_pages):
            page = doc[page_num]
            
            # Extract text blocks
            text_blocks.extend(self._extract_text_blocks(page, page_num))
            
            # Extract images (optional - continue if it fails)
            try:
                images.extend(self._extract_images(page, page_num))
            except Exception as e:
                print(f"Warning: Image extraction failed for page {page_num + 1}: {e}")
                # Continue without images for this page
        
        doc.close()
        
        return {
            "text_blocks": text_blocks,
            "images": images,
            "total_pages": total_pages
        }
    
    def _extract_text_blocks(self, page: fitz.Page, page_num: int) -> List[Dict[str, Any]]:
        """Extract text blocks with metadata from a page."""
        blocks = []
        text_dict = page.get_text("dict")
        
        for block in text_dict.get("blocks", []):
            if "lines" in block:  # Text block
                block_text = ""
                font_sizes = []
                bbox = block.get("bbox", [0, 0, 0, 0])
                
                for line in block.get("lines", []):
                    for span in line.get("spans", []):
                        text = span.get("text", "").strip()
                        if text:
                            block_text += text + " "
                            font_sizes.append(span.get("size", 12))
                
                block_text = block_text.strip()
                if block_text:
                    self.block_counter += 1
                    avg_font_size = sum(font_sizes) / len(font_sizes) if font_sizes else 12
                    
                    blocks.append({
                        "block_id": f"b{self.block_counter}",
                        "page": page_num + 1,
                        "type": "text",
                        "text": block_text,
                        "font_size": round(avg_font_size, 2),
                        "bbox": [round(coord, 2) for coord in bbox],
                        "font_weight": "bold" if any(span.get("flags", 0) & 16 for line in block.get("lines", []) for span in line.get("spans", [])) else "normal"
                    })
        
        return blocks
    
    def _extract_images(self, page: fitz.Page, page_num: int) -> List[Dict[str, Any]]:
        """Extract images with metadata from a page."""
        images = []
        image_list = page.get_images()
        
        # Get image rectangles from page display list (more reliable)
        image_rects_dict = {}
        try:
            # Get all image rectangles from the page
            for img_info in page.get_images(full=True):
                xref = img_info[0]
                try:
                    rects = page.get_image_rects(xref)
                    if rects:
                        image_rects_dict[xref] = rects[0]  # Use first occurrence
                except:
                    pass
        except:
            pass
        
        for img_index, img in enumerate(image_list):
            try:
                xref = img[0]
                base_image = page.parent.extract_image(xref)
                image_bytes = base_image["image"]
                
                # Get bounding box - try multiple methods
                bbox = None
                
                # Method 1: Use pre-fetched rects
                if xref in image_rects_dict:
                    rect = image_rects_dict[xref]
                    bbox = [rect.x0, rect.y0, rect.x1, rect.y1]
                else:
                    # Method 2: Try get_image_rects
                    try:
                        rects = page.get_image_rects(xref)
                        if rects:
                            rect = rects[0]
                            bbox = [rect.x0, rect.y0, rect.x1, rect.y1]
                    except:
                        pass
                
                # Method 3: Fallback - use page dimensions as placeholder
                if bbox is None:
                    bbox = [0, 0, page.rect.width, page.rect.height]
                
                self.block_counter += 1
                images.append({
                    "block_id": f"b{self.block_counter}",
                    "page": page_num + 1,
                    "type": "image",
                    "bbox": [round(coord, 2) for coord in bbox],
                    "image_data": image_bytes,
                    "width": base_image.get("width", 0),
                    "height": base_image.get("height", 0)
                })
            except Exception as e:
                # Skip images that can't be extracted
                print(f"Warning: Could not extract image {img_index} from page {page_num + 1}: {e}")
                continue
        
        return images
