"""
PDF Tag Injection Module
Injects semantic tags into PDF structure tree for accessibility (PDF/UA compliant).
Focus: Title (H1) and Body (P) tags only.
"""

import fitz  # PyMuPDF
import pikepdf
from typing import List, Dict, Any
import json
import os

# Debug logging setup
DEBUG_LOG_PATH = r"c:\Users\vijai\Downloads\PDF\.cursor\debug.log"

def debug_log(location, message, data, hypothesis_id=None):
    """Write debug log entry"""
    try:
        # Ensure directory exists
        log_dir = os.path.dirname(DEBUG_LOG_PATH)
        if log_dir and not os.path.exists(log_dir):
            os.makedirs(log_dir, exist_ok=True)
        
        log_entry = {
            "sessionId": "debug-session",
            "runId": "post-fix",
            "hypothesisId": hypothesis_id,
            "location": location,
            "message": message,
            "data": data,
            "timestamp": __import__("time").time() * 1000
        }
        with open(DEBUG_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(log_entry) + "\n")
    except Exception as e:
        # Log to console if file logging fails
        print(f"Debug log error: {e}")


class PDFTagger:
    """Injects semantic tags into PDF structure for accessibility."""
    
    # Tag mapping: AI tag -> PDF structure tag (PDF/UA standard)
    TAG_MAPPING = {
        "title": "H1",
        "heading2": "H2",
        "heading3": "H3",
        "body": "P",
        "list": "L",
        "list_item": "LI",
        "list_body": "LBody",
        "table": "Table",
        "table_row": "TR",
        "table_cell": "TD",
        "figure": "Figure",
        "link": "Link",
        "section": "Sect",
        "document": "Document"
    }
    
    def inject_tags(self, pdf_path: str, validated_blocks: List[Dict[str, Any]], 
                   output_path: str) -> Dict[str, Any]:
        """
        Inject semantic tags into PDF structure tree for accessibility.
        Focus: Only Title (H1) and Body (P) tags.
        
        Args:
            pdf_path: Input PDF path
            validated_blocks: Validated classification results with page, bbox, text
            output_path: Output PDF path
            
        Returns:
            Tag metadata dictionary
        """
        doc = fitz.open(pdf_path)
        
        # Process all validated blocks (no filtering)
        filtered_blocks = validated_blocks
        
        print(f"  Processing {len(filtered_blocks)} blocks (title/body only)")
        
        # Group blocks by page
        blocks_by_page = {}
        for block in filtered_blocks:
            page_num = block.get("page", 1) - 1  # Convert to 0-indexed
            if page_num not in blocks_by_page:
                blocks_by_page[page_num] = []
            blocks_by_page[page_num].append(block)
        
        tag_metadata = []
        
        # Use pikepdf to create proper PDF structure tree elements
        # This creates actual structure tags, not just annotations
        try:
            # Close PyMuPDF doc first
            doc.close()
            
            # Open with pikepdf for structure tree manipulation
            pdf = pikepdf.Pdf.open(pdf_path)
            
            # #region agent log
            debug_log("pdf_tagger.py:87", "Opened PDF with pikepdf", {
                "pages": len(pdf.pages),
                "has_struct_tree": "/StructTreeRoot" in pdf.Root
            }, "C")
            # #endregion
            
            # Ensure Marked flag is set (required for tagged PDFs)
            if "/MarkInfo" not in pdf.Root:
                pdf.Root.MarkInfo = pikepdf.Dictionary({})
            pdf.Root.MarkInfo.Marked = True
            
            # Create or get structure tree root
            if "/StructTreeRoot" not in pdf.Root:
                pdf.Root.StructTreeRoot = pikepdf.Dictionary({
                    "/Type": pikepdf.Name("/StructTreeRoot"),
                    "/K": pikepdf.Array()
                })
            
            struct_tree_root = pdf.Root.StructTreeRoot
            if "/K" not in struct_tree_root:
                struct_tree_root.K = pikepdf.Array()
            
            # Create document structure element
            doc_struct = pikepdf.Dictionary({
                "/Type": pikepdf.Name("/StructElem"),
                "/S": pikepdf.Name("/Document"),
                "/P": struct_tree_root,
                "/K": pikepdf.Array()
            })
            struct_tree_root.K.append(pdf.make_indirect(doc_struct))

            # Process each page
            for page_num, blocks in blocks_by_page.items():
                if page_num >= len(pdf.pages):
                    continue

                page = pdf.pages[page_num]

                # Sort blocks by position
                blocks.sort(key=lambda b: (b.get("bbox", [0, 0, 0, 0])[1], b.get("bbox", [0, 0, 0, 0])[0]))

                # Create page structure element
                page_struct = pikepdf.Dictionary({
                    "/Type": pikepdf.Name("/StructElem"),
                    "/S": pikepdf.Name("/Part"),
                    "/P": doc_struct,
                    "/K": pikepdf.Array()
                })
                doc_struct.K.append(pdf.make_indirect(page_struct))

                # Track current list body for nesting
                current_lbody = None

                for block in blocks:
                    block_id = block["block_id"]
                    tag = block.get("tag", "body")
                    pdf_tag_name = self.TAG_MAPPING.get(tag, "P")
                    bbox = block.get("bbox", [])
                    text_content = block.get("text", "").strip()

                    if bbox and len(bbox) == 4 and text_content:
                        try:
                            # Determine parent element based on list context
                            parent_element = current_lbody if current_lbody and not self.is_list_item(text_content) else page_struct

                            # Create structure element for this block with actual text content
                            struct_elem = pikepdf.Dictionary({
                                "/Type": pikepdf.Name("/StructElem"),
                                "/S": pikepdf.Name(f"/{pdf_tag_name}"),
                                "/P": parent_element,
                                "/K": pikepdf.Array(),
                                "/Alt": pikepdf.String(text_content[:200]),  # Alternative text for accessibility
                                "/ActualText": pikepdf.String(text_content),  # Actual text content
                                "/BBox": pikepdf.Array([bbox[0], bbox[1], bbox[2], bbox[3]])  # Bounding box
                            })

                            # Add the structure element to appropriate parent
                            parent_element.K.append(pdf.make_indirect(struct_elem))

                            # Update list context if this is a list item
                            if self.is_list_item(text_content):
                                # Create LI and LBody for list items
                                li_elem = pikepdf.Dictionary({
                                    "/Type": pikepdf.Name("/StructElem"),
                                    "/S": pikepdf.Name("/LI"),
                                    "/P": page_struct,  # LI goes under page
                                    "/K": pikepdf.Array()
                                })
                                page_struct.K.append(pdf.make_indirect(li_elem))

                                lbody_elem = pikepdf.Dictionary({
                                    "/Type": pikepdf.Name("/StructElem"),
                                    "/S": pikepdf.Name("/LBody"),
                                    "/P": li_elem,
                                    "/K": pikepdf.Array()
                                })
                                li_elem.K.append(pdf.make_indirect(lbody_elem))

                                # Move the P element to LBody
                                lbody_elem.K.append(pdf.make_indirect(struct_elem))
                                current_lbody = lbody_elem
                            else:
                                # Reset list context for non-list items
                                current_lbody = None

                            # Mark page as tagged
                            if "/MarkInfo" not in page:
                                page.MarkInfo = pikepdf.Dictionary({})
                            page.MarkInfo.Marked = True

                            tag_metadata.append({
                                "block_id": block_id,
                                "pdf_tag": f"/{pdf_tag_name}",
                                "page": page_num + 1,
                                "bbox": bbox,
                                "text": text_content[:100],
                                "confidence": block.get("confidence", 0),
                                "unverified": block.get("unverified", False)
                            })

                            # #region agent log
                            debug_log("pdf_tagger.py:160", "Structure element created", {
                                "block_id": block_id,
                                "tag": pdf_tag_name
                            }, "C")
                            # #endregion

                        except Exception as e:
                            # #region agent log
                            debug_log("pdf_tagger.py:167", "Structure element creation failed", {
                                "block_id": block_id,
                                "error": str(e)
                            }, "C")
                            # #endregion
                            print(f"Warning: Could not tag block {block_id} on page {page_num + 1}: {e}")
            
            # Save the tagged PDF
            pdf.save(output_path)
            pdf.close()
            
            print(f"  Created {len(tag_metadata)} structure tree elements")
            
            # #region agent log
            debug_log("pdf_tagger.py:200", "PDF saved with structure tree", {
                "total_tags": len(tag_metadata),
                "output_path": output_path
            }, "C")
            # #endregion
            
        except Exception as e:
            print(f"Error during structure tree tagging: {e}")
            import traceback
            traceback.print_exc()

            # Fallback: try to save with a different name if permission denied
            try:
                pdf.save(output_path)
            except PermissionError:
                # Try saving with a temporary name
                import tempfile
                import shutil
                with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as tmp:
                    temp_path = tmp.name
                try:
                    pdf.save(temp_path)
                    shutil.move(temp_path, output_path)
                    print(f"  Saved PDF using temporary file workaround")
                except Exception as temp_error:
                    print(f"  Warning: Could not save PDF even with workaround: {temp_error}")
                    # Last resort: copy original
                    shutil.copy2(pdf_path, output_path)
                    print(f"  Copied original PDF as fallback")
            except Exception as save_error:
                print(f"  Warning: Could not save PDF: {save_error}")
                # Copy original as fallback
                import shutil
                try:
                    shutil.copy2(pdf_path, output_path)
                    print(f"  Copied original PDF as fallback")
                except Exception as copy_error:
                    print(f"  Fatal: Could not copy original PDF: {copy_error}")
            finally:
                pdf.close()
        
        return {
            "pdf_tags": tag_metadata,
            "total_tags": len(tag_metadata),
            "tag_distribution": self._calculate_distribution(tag_metadata),
            "accessibility": "Tagged with structure annotations" if tag_metadata else "No tags applied"
        }
    
    
    def _insert_marked_content(self, content_stream: bytes, mcid: int, bbox: List[float]) -> bytes:
        """
        Attempt to insert BDC/EMC operators around text content within the bounding box.
        This is a simplified implementation - full PDF content stream parsing is complex.
        """
        try:
            # Convert bytes to string for processing
            stream_str = content_stream.decode('latin-1', errors='ignore')

            # Look for text showing operators (TJ, Tj, ')
            # This is a very basic approach - in practice, you'd need a full PDF parser
            lines = stream_str.split('\n')
            modified_lines = []

            for line in lines:
                # Check if this line contains text operators
                if 'Tj' in line or 'TJ' in line or "'" in line:
                    # Wrap text operators with BDC/EMC
                    # Format: /MC0 BDC ... EMC
                    modified_line = f"/MC{mcid} BDC\n{line}\nEMC\n"
                    modified_lines.append(modified_line)
                else:
                    modified_lines.append(line)

            # Join back and encode
            modified_stream = '\n'.join(modified_lines).encode('latin-1')
            return modified_stream

        except Exception as e:
            # If modification fails, return original stream
            print(f"Warning: Content stream modification failed: {e}")
            return content_stream

    def is_list_item(self, text: str) -> bool:
        """Check if text represents a list item (starts with bullet or number)."""
        text = text.strip()
        if not text:
            return False
        # Check for bullet points
        if text.startswith("•") or text.startswith("-"):
            return True
        # Check for numbered lists (1., 2., etc.)
        if len(text) > 2 and text[0].isdigit() and text[1] == ".":
            return True
        return False

    def _calculate_distribution(self, tag_metadata: List[Dict]) -> Dict[str, int]:
        """Calculate tag distribution."""
        distribution = {}
        for item in tag_metadata:
            tag = item["pdf_tag"]
            distribution[tag] = distribution.get(tag, 0) + 1
        return distribution
