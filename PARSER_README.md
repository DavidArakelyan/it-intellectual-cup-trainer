# PDF Parser Documentation

## Overview

The `parser.py` module extracts questions, answers, and explanations from IT Intellectual Cup PDF questionnaires and creates a JSON cache for efficient loading.

## Features

- **Hash-based caching**: Only reparses PDFs when content changes
- **Automatic question detection**: Identifies question patterns in Armenian text
- **Answer extraction**: Separates answers from questions
- **Explanation parsing**: Extracts explanations when available
- **Image marker detection**: Identifies questions that reference images/diagrams
- **Duplet handling**: Special processing for multi-part questions
- **Statistics**: Provides detailed parsing statistics

## Usage

### Prerequisites

**Important:** You must activate the virtual environment before running the parser:

```bash
# Activate virtual environment
source venv/bin/activate  # Mac/Linux
# OR
venv\Scripts\activate     # Windows

# If dependencies aren't installed yet:
pip install -r requirements.txt
```

### Basic Usage

**Option 1: Using the helper script (recommended - automatically activates venv):**
```bash
./parse.sh
```

**Option 2: Manual activation:**
```bash
source venv/bin/activate  # Activate venv first
python parser.py
```

This will:
1. Scan `uploads/` directory (in the project root) for PDF files
2. Parse each PDF (or use cache if unchanged)
3. Generate `questions_cache.json`
4. Export `quiz_questions.json` for the quiz app
5. Display statistics

**To add new files:**
1. Place PDF files in the `uploads/` directory
2. Run `./parse.sh` (or `python parser.py` with venv activated)

### Command-Line Options

**Using the helper script:**
```bash
# Parse PDFs from default uploads/ directory
./parse.sh

# Parse PDFs from a specific directory
./parse.sh --directory /path/to/pdfs
./parse.sh -d /path/to/pdfs

# Parse a single PDF file
./parse.sh --file path/to/file.pdf
./parse.sh -f path/to/file.pdf

# Specify custom cache and output files
./parse.sh --cache my_cache.json --output my_questions.json
./parse.sh -c my_cache.json -o my_questions.json

# Show help
./parse.sh --help
```

**Or manually (with venv activated):**
```bash
source venv/bin/activate  # Activate venv first
python parser.py [options]
```

### Programmatic Usage

```python
from parser import ITQuizParser

# Initialize parser
parser = ITQuizParser(cache_file="questions_cache.json")

# Parse a single file
result = parser.parse_pdf("path/to/file.pdf")

# Parse entire directory
cache = parser.parse_directory("/path/to/pdfs")

# Get all questions as flat list
all_questions = parser.get_all_questions()

# Get statistics
stats = parser.get_statistics()

# Export for quiz app
parser.export_for_quiz_app("quiz_questions.json")
```

## Cache Format

The cache file (`questions_cache.json`) has the following structure:

```json
{
  "questions/filename.pdf": {
    "hash": "sha256_hash_of_file",
    "filename": "filename.pdf",
    "parsed_date": null,
    "total_questions": 35,
    "questions": [
      {
        "question_number": 1,
        "question": "Question text in Armenian",
        "answer": "Answer text",
        "explanation": "Explanation text or null",
        "has_image_marker": false,
        "images": []
      }
    ]
  }
}
```

## Question Detection

The parser identifies questions using these patterns:

### Question Markers
- `Հարց 1.`
- `Հարց 2։`
- `Հարց 13.`

### Answer Markers
- `Պատասխան.`
- `Պատ.`
- `Պատ:`

### Explanation Markers
- `Մեկնաբանություն.`
- `Մեկն.`
- `Մեկն:`

### Image Markers
Questions containing these keywords are flagged as having images:
- `բաշխանյութ` (handout)
- `նկար` (picture)
- `պատկեր` (image)
- `ձեզ տրված` (given to you)
- `ուշադրություն, հարցի մեջ` (attention, in the question)
- `ձեր առջև` (before you)

## Special Handling

### Duplet Questions

Questions containing "դուպլետ" or "երկու հարց" are marked as multi-part:

```json
{
  "is_duplet": true,
  "answer_parts": [
    {
      "part": "a",
      "answer": "First part answer"
    },
    {
      "part": "b",
      "answer": "Second part answer"
    }
  ]
}
```

## Cache Invalidation

The parser automatically detects when PDFs have changed using SHA256 hashing:

1. On first run, all PDFs are parsed
2. Hash is stored in cache
3. On subsequent runs, only changed files are reparsed
4. Cache is updated incrementally

## Statistics

The parser provides detailed statistics:

```python
stats = parser.get_statistics()
# Returns:
# {
#   'total_files': 4,
#   'total_questions': 122,
#   'questions_with_explanations': 107,
#   'questions_with_images': 27,
#   'files': {
#     'questions/file1.pdf': {
#       'total': 35,
#       'with_explanation': 21,
#       'with_images': 10
#     }
#   }
# }
```

## Integration with Quiz App

The quiz app automatically loads from the cache:

1. Run `parser.py` to generate cache
2. Run `app.py` to start quiz
3. App loads all questions from cache
4. Questions are served randomly to users

## Text Cleaning

The parser automatically:
- Normalizes whitespace
- Removes extra spaces
- Fixes common OCR issues
- Handles Armenian punctuation (`․` vs `.`)

## Error Handling

The parser includes comprehensive error handling:

- File access errors
- PDF parsing errors
- JSON serialization errors
- Malformed question patterns

All errors are logged with descriptive messages.

## Performance

- **Caching**: Only changed files are reparsed
- **Incremental updates**: Existing cache entries are preserved
- **Memory efficient**: Streams PDF text page by page
- **Fast**: Parses ~50 questions in under 1 second

## Extending the Parser

### Adding New Question Types

```python
def _handle_new_question_type(self, questions: List[Dict]) -> List[Dict]:
    """Process special question type"""
    for q in questions:
        if 'special_marker' in q['question']:
            q['special_type'] = True
    return questions
```

### Custom Text Cleaning

```python
def _clean_text(self, text: str) -> str:
    """Add custom cleaning rules"""
    text = super()._clean_text(text)
    # Add your custom cleaning
    text = text.replace('custom_pattern', 'replacement')
    return text
```

### Image Extraction

To extract actual images from PDFs:

```python
def _extract_images(self, pdf_path: str, page_num: int):
    """Extract images from PDF page"""
    doc = fitz.open(pdf_path)
    page = doc[page_num]
    images = page.get_images()
    # Process images...
```

## Troubleshooting

### No questions found

- Check PDF text extraction: `pdftotext file.pdf -`
- Verify question format matches patterns
- Check for OCR errors in Armenian text

### Wrong questions parsed

- Review question markers in PDF
- Check for merged questions
- Verify answer/explanation separation

### Cache not updating

- Delete cache file: `rm questions_cache.json`
- Run parser again: `python parser.py`
- Check file permissions

## Dependencies

- **PyMuPDF** (fitz): PDF text extraction
- **hashlib**: File hashing (built-in)
- **json**: Cache serialization (built-in)
- **re**: Pattern matching (built-in)

## File Structure

```
it_quiz_app/
├── parser.py              # Main parser module
├── questions_cache.json   # Generated cache
├── quiz_questions.json    # Exported for quiz app
└── uploads/              # PDF files to parse (default directory)
    ├── README.md         # Instructions for adding files
    ├── file1.pdf
    ├── file2.pdf
    └── file3.pdf
```

**Note:** The `uploads/` directory is created automatically. Simply place your PDF files there and run the parser.

## Testing

```bash
# Test single file
python -c "from parser import ITQuizParser; p = ITQuizParser(); p.parse_pdf('test.pdf')"

# Test directory
python parser.py

# Verify cache
python -c "import json; print(json.load(open('questions_cache.json')))"
```

## Best Practices

1. **Run parser after adding new PDFs**
2. **Commit cache to version control** (optional)
3. **Review statistics** after parsing
4. **Backup cache** before major changes
5. **Test with sample questions** first

## Example Output

```
Starting PDF parsing...
============================================================

Found 4 PDF files to process
============================================================

Parsing: /path/to/file1.pdf
⟳ Parsing file (new or changed)
✓ Found 35 questions

Parsing: /path/to/file2.pdf
✓ Using cached version (hash matches)

Cache saved to questions_cache.json

============================================================
✓ Cache updated successfully

============================================================
STATISTICS
============================================================
Total files parsed: 4
Total questions: 122
Questions with explanations: 107
Questions with image markers: 27

✓ Exported 122 questions to quiz_questions.json

============================================================
✓ Parsing complete!
============================================================
```
