# Uploads Directory

Place your PDF quiz files in this directory to be parsed.

## How to Add Files

1. Copy your PDF files to this directory:
   ```bash
   cp /path/to/your/quiz.pdf uploads/
   ```

2. Run the parser:
   ```bash
   # Easy way (automatically activates virtual environment):
   ./parse.sh
   
   # Or manually:
   source venv/bin/activate
   python parser.py
   ```

The parser will automatically:
- Detect all PDF files in this directory
- Parse questions, answers, and explanations
- Update the cache (only changed files are reparsed)
- Export to `quiz_questions.json` for the quiz app

## File Format Requirements

PDFs should contain Armenian text with the following format:

- **Question markers**: `Հարց 1.` or `Հարց 1։`
- **Answer markers**: `Պատասխան:` or `Պատ:`
- **Explanation markers** (optional): `Մեկնաբանություն:` or `Մեկն:`

## Using a Different Directory

You can parse files from a different directory using:

```bash
./parse.sh --directory /path/to/your/pdfs
```

Or parse a single file:

```bash
./parse.sh --file /path/to/single/file.pdf
```

**Note:** Make sure to activate the virtual environment first if running `python parser.py` directly:
```bash
source venv/bin/activate
```

