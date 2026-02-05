"""
Main Application Orchestrator
End-to-end PDF tagging pipeline.
"""

import sys
import json
import os
from pathlib import Path
from typing import Dict
from pdf_extractor import PDFExtractor
from pre_ai_processor import PreAIProcessor
from gemini_classifier import GeminiClassifier
from validator import ClassificationValidator
from pdf_tagger import PDFTagger
from logger import ProcessLogger


class PDFTaggingPipeline:
    """Orchestrates the complete PDF tagging workflow."""
    
    def __init__(self, gemini_api_key: str = None, use_api: bool = True):
        """
        Initialize pipeline.
        
        Args:
            gemini_api_key: Optional Gemini API key (otherwise from env)
            use_api: If True, call API; if False, use cached responses
        """
        self.extractor = PDFExtractor()
        self.pre_processor = PreAIProcessor()
        self.validator = ClassificationValidator(min_confidence=0.7)
        self.tagger = PDFTagger()
        self.logger = None  # Will be initialized in process_pdf
        self._gemini_api_key = gemini_api_key  # Store for later use
        self.use_api = use_api  # Store API usage flag
    
    def process_pdf(self, input_path: str, output_path: str) -> Dict:
        """
        Process PDF through complete pipeline.
        
        Args:
            input_path: Input PDF file path
            output_path: Output tagged PDF file path
            
        Returns:
            Processing results dictionary
        """
        print(f"Processing PDF: {input_path}")
        
        # Initialize logger
        self.logger = ProcessLogger(output_path)
        print(f"Log folder: {self.logger.get_log_folder()}")
        
        # Get API key for classifier
        import os
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key and hasattr(self, '_gemini_api_key'):
            api_key = self._gemini_api_key
        
        # Initialize classifier with logger and cache
        from response_cache import ResponseCache
        cache = ResponseCache()
        self.classifier = GeminiClassifier(api_key=api_key, logger=self.logger, 
                                          use_api=self.use_api, cache=cache)
        
        try:
            # Step 1: Extract content
            print("Step 1: Extracting content...")
            content = self.extractor.extract_content(input_path)
            print(f"  Extracted {len(content['text_blocks'])} text blocks and {len(content['images'])} images")
            
            # Save extracted text and images
            self.logger.save_extracted_text(content['text_blocks'], content['images'], input_path)
            self.logger.save_extracted_images(content['images'], input_path)
            
            # Step 2: Pre-AI structuring
            print("Step 2: Structuring content...")
            structured = self.pre_processor.structure_blocks(content)
            print(f"  Structured {structured['statistics']['total_blocks']} blocks")
            
            # Step 3: AI classification
            print("Step 3: AI classification with Gemini Flash 2.5...")
            classified = self.classifier.classify_blocks(structured)
            print(f"  Classified {len(classified['classified_blocks'])} blocks")
            
            # Step 4: Validation
            print("Step 4: Validating classifications...")
            validated = self.validator.validate(classified['classified_blocks'])
            print(f"  Validated: {validated['validation_summary']['titles']} titles, "
                  f"{validated['validation_summary']['bodies']} bodies, "
                  f"{validated['validation_summary']['unverified']} unverified")
            
            # Merge validated blocks with original block metadata (page, bbox, etc.)
            original_blocks_dict = {block['block_id']: block for block in structured['blocks']}
            enriched_blocks = []
            for validated_block in validated['validated_blocks']:
                block_id = validated_block['block_id']
                original_block = original_blocks_dict.get(block_id, {})
                # Merge: validated classification + original metadata
                enriched_block = {
                    **original_block,  # Original metadata (page, bbox, text, etc.)
                    **validated_block  # Classification (tag, confidence, unverified, etc.)
                }
                enriched_blocks.append(enriched_block)
            
            # Step 5: Tag injection
            print("Step 5: Injecting tags into PDF...")
            tag_metadata = self.tagger.inject_tags(
                input_path,
                enriched_blocks,
                output_path
            )
            print(f"  Injected {tag_metadata['total_tags']} tags")
            
            # Step 6: Save metadata
            metadata_path = Path(output_path).with_suffix('.json')
            metadata = {
                "input_pdf": input_path,
                "output_pdf": output_path,
                "processing_summary": {
                    "total_blocks": structured['statistics']['total_blocks'],
                    "images": len(content['images']),
                    "pages": content['total_pages']
                },
                "classification": validated['validation_summary'],
                "tag_metadata": tag_metadata
            }
            
            with open(metadata_path, 'w', encoding='utf-8') as f:
                json.dump(metadata, f, indent=2, ensure_ascii=False)
            
            print(f"Step 6: Saved metadata to {metadata_path}")
            print(f"\n✓ Processing complete!")
            print(f"  Output PDF: {output_path}")
            print(f"  Metadata: {metadata_path}")
            print(f"  Log folder: {self.logger.get_log_folder()}")
            
            return metadata
            
        except Exception as e:
            print(f"\n✗ Error during processing: {e}")
            print("Returning original PDF as fallback...")
            
            # Fallback: copy original PDF
            import shutil
            try:
                shutil.copy2(input_path, output_path)
                print(f"Original PDF copied to {output_path}")
            except Exception as copy_error:
                print(f"Failed to copy original PDF: {copy_error}")
            
            raise


def main():
    """Main entry point."""
    if len(sys.argv) < 3:
        print("Usage: python main.py <input.pdf> <output.pdf> [use_api]")
        print("\nArguments:")
        print("  input.pdf   - Input PDF file")
        print("  output.pdf  - Output PDF file")
        print("  use_api     - 0 = use cached responses (skip API calls)")
        print("                1 = call API (default)")
        print("\nExample:")
        print("  python main.py document.pdf tagged_document.pdf 0  # Use cache")
        print("  python main.py document.pdf tagged_document.pdf 1  # Call API")
        sys.exit(1)
    
    input_path = sys.argv[1]
    output_path = sys.argv[2]
    
    # Parse use_api argument (default to 1 if not provided)
    use_api = 1
    if len(sys.argv) >= 4:
        try:
            use_api = int(sys.argv[3])
            if use_api not in [0, 1]:
                print(f"Warning: Invalid use_api value '{sys.argv[3]}'. Using default (1)")
                use_api = 1
        except ValueError:
            print(f"Warning: Invalid use_api value '{sys.argv[3]}'. Using default (1)")
            use_api = 1
    
    # Validate input file exists
    if not os.path.exists(input_path):
        print(f"Error: Input file not found: {input_path}")
        sys.exit(1)
    
    # Check for API key (only needed if use_api=1)
    api_key = None
    if use_api == 1:
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            print("Warning: GEMINI_API_KEY not found in environment.")
            print("Please set it in .env file or as environment variable.")
            api_key = input("Enter Gemini API key (or press Enter to exit): ").strip()
            if not api_key:
                print("Exiting...")
                sys.exit(1)
    else:
        print("Mode: Using cached responses (API calls disabled)")
    
    # Run pipeline
    pipeline = PDFTaggingPipeline(gemini_api_key=api_key, use_api=use_api == 1)
    try:
        pipeline.process_pdf(input_path, output_path)
    except Exception as e:
        print(f"\nFatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
