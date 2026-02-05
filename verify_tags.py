"""
Script to verify tags in the output PDF
"""

import fitz
import pikepdf
import json

def verify_pdf_tags(pdf_path):
    """Verify what tags/annotations are in the PDF"""
    doc = fitz.open(pdf_path)

    print(f"PDF: {pdf_path}")
    print(f"Pages: {len(doc)}")

    # Check structure tree using pikepdf
    try:
        pdf = pikepdf.Pdf.open(pdf_path)
        has_struct_tree = "/StructTreeRoot" in pdf.Root
        print(f"Has structure tree: {has_struct_tree}")
        pdf.close()
    except Exception as e:
        print(f"Error checking structure tree: {e}")
        has_struct_tree = False

    print()

    # Check structure tree details
    if has_struct_tree:
        try:
            pdf = pikepdf.Pdf.open(pdf_path)
            struct_tree_root = pdf.Root.StructTreeRoot
            if "/K" in struct_tree_root:
                print(f"Structure tree has {len(struct_tree_root.K)} top-level elements")
            pdf.close()
        except Exception as e:
            print(f"Error reading structure tree: {e}")
    else:
        print("No structure tree found.")

    print()

    total_annots = 0
    for page_num, page in enumerate(doc, 1):
        annots = list(page.annots())
        if annots:
            print(f"Page {page_num}: {len(annots)} annotations")
            for i, annot in enumerate(annots, 1):
                info = annot.info
                print(f"  Annotation {i}:")
                print(f"    Type: {annot.type}")
                print(f"    Title: {info.get('title', 'N/A')}")
                print(f"    Content: {info.get('content', 'N/A')[:100]}")
                print(f"    Rect: {annot.rect}")
        total_annots += len(annots)

    print(f"\nTotal annotations: {total_annots}")
    doc.close()

def extract_tags(pdf_path, output_file):
    """Extract tags from PDF and save to file"""
    tags = []

    try:
        pdf = pikepdf.Pdf.open(pdf_path)

        if "/StructTreeRoot" in pdf.Root:
            struct_tree_root = pdf.Root.StructTreeRoot

            # Recursively extract tags from structure tree
            def extract_from_tree(node, path="", level=0):
                if hasattr(node, 'K') and node.K:
                    for i, child_ref in enumerate(node.K):
                        try:
                            child = pdf.make_indirect(child_ref)
                            if hasattr(child, 'S'):
                                tag_type = str(child.S)
                                tag_info = {
                                    'type': tag_type,
                                    'path': f"{path}/{i}",
                                    'level': level
                                }

                                # Extract additional info if available
                                if hasattr(child, 'Alt'):
                                    tag_info['alt'] = str(child.Alt)
                                if hasattr(child, 'ActualText'):
                                    tag_info['actual_text'] = str(child.ActualText)
                                if hasattr(child, 'BBox'):
                                    tag_info['bbox'] = [float(x) for x in child.BBox]

                                tags.append(tag_info)

                                # Recurse into children
                                extract_from_tree(child, f"{path}/{i}", level + 1)
                        except Exception as e:
                            print(f"Warning: Could not process structure element {path}/{i}: {e}")

            extract_from_tree(struct_tree_root)

        pdf.close()

    except Exception as e:
        print(f"Error extracting tags: {e}")

    # Save to file
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(tags, f, indent=2, ensure_ascii=False)

    print(f"Extracted {len(tags)} tags from {pdf_path} to {output_file}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "extract":
        if len(sys.argv) < 4:
            print("Usage: python verify_tags.py extract <pdf_path> <output_file>")
        else:
            extract_tags(sys.argv[2], sys.argv[3])
    else:
        verify_pdf_tags("output.pdf")
