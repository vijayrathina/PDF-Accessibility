# AI-Driven PDF Tagging Application

This application processes PDF documents, extracts text and images, uses Gemini Flash 2.5 to classify content as Title/Body, and writes semantic tags back into the PDF structure.

## Features

- Extract text and images from PDFs with metadata (font size, position, page number)
- AI-powered classification using Gemini Flash 2.5
- Semantic tag injection into PDF structure tree (/H1 for titles, /P for body)
- Preserves original PDF layout and content
- Generates tag metadata JSON for audit/debug

## Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Set up environment variables:
Create a `.env` file in the project root:
```
GEMINI_API_KEY=your_api_key_here
```

## Usage

### Basic Usage (with API calls)
```bash
python main.py input.pdf output.pdf 1
```

### Using Cached Responses (skip API calls)
```bash
python main.py input.pdf output.pdf 0
```

**Arguments:**
- `input.pdf` - Input PDF file
- `output.pdf` - Output PDF file  
- `use_api` (optional) - `0` = use cached responses, `1` = call API (default: 1)

**Note:** When using `0`, the application will use previously cached AI responses from the `ai_cache/` folder. If no cache exists, it will use fallback classification based on font size and position.

Or use as a module:
```python
from pdf_tagger import PDFTagger

tagger = PDFTagger()
tagger.process_pdf("input.pdf", "output.pdf")
```

## Requirements

- Python 3.8+
- Gemini API key
- PDF files ≤ 50 pages (for optimal performance)

## Output

- Tagged PDF file with semantic structure
- `tag_metadata.json` - Classification results and tag mappings
