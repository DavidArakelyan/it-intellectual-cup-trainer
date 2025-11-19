# IT Intellectual Cup Quiz - Quick Start Guide

## 📦 What's Included

Your package now includes a complete PDF parser and quiz system with **122 real questions** from the IT Intellectual Cup competitions (2019, 2022, 2023, 2024).

## 🚀 Quick Start (3 Steps)

### Step 1: Extract the Files
```bash
unzip it_quiz_app.zip
cd it_quiz_app
```

### Step 2: Install Dependencies
```bash
# Create virtual environment
python3 -m venv venv

# Activate it
source venv/bin/activate  # Mac/Linux
# OR
venv\Scripts\activate     # Windows

# Install packages
pip install -r requirements.txt
```

### Step 3: Run the Quiz
```bash
# Set your API key
export ANTHROPIC_API_KEY=your_key_here  # Mac/Linux
# OR
set ANTHROPIC_API_KEY=your_key_here     # Windows

# Start the app
python app.py
```

Then open: http://localhost:5003

## 📊 Parser Features

The included parser has already extracted all questions from your PDFs:

### Statistics from Your Documents
- **Total Questions**: 122
- **Questions with Explanations**: 107 (87%)
- **Questions with Images**: 27 (22%)

### Per-File Breakdown
1. **2022 Questionnaire**: 35 questions (21 explanations, 10 images)
2. **2023 Questionnaire**: 36 questions (35 explanations, 2 images)
3. **2024 Questionnaire**: 1 question (1 explanation, 0 images)
4. **2019 Questionnaire**: 50 questions (50 explanations, 15 images)

## 🔄 Updating Questions

### Adding New PDFs

1. Place your PDF files in a folder
2. Run the parser:

```bash
python parser.py
```

This will:
- Extract all questions, answers, and explanations
- Generate `questions_cache.json`
- Only reparse changed files (uses hash checking)
- Export `quiz_questions.json` for the app

### Parser Output

The parser creates two files:

**questions_cache.json** - Full cache with metadata:
```json
{
  "questions/filename.pdf": {
    "hash": "sha256_hash",
    "total_questions": 35,
    "questions": [...]
  }
}
```

**quiz_questions.json** - Simplified format for the app:
```json
[
  {
    "question": "Question text",
    "answer": "Answer text",
    "explanation": "Explanation",
    "source": "questions/file.pdf",
    "question_number": 1
  }
]
```

## 🎮 Using the Quiz

### Start a Quiz
1. Click "Սկսել վարժանքը" (Start Training)
2. Read the question carefully
3. You have 60 seconds to answer
4. Type your answer in Armenian
5. Click "Ուղարկել" (Submit)

### Get Feedback
- Claude AI evaluates your answer
- See if it's correct or incorrect
- View the correct answer
- Read the explanation (if available)

### Continue
- Click "Հաջորդ հարցը" (Next Question) for another random question
- Or click "Ավարտել" (End) to see your statistics

### View Statistics
At the end, see:
- Total questions answered
- Correct vs incorrect count
- Accuracy percentage
- Total time spent
- Average time per question

## 🔧 Advanced Usage

### Custom PDF Directory

Edit `parser.py`, line with `uploads_dir`:
```python
uploads_dir = "/your/custom/path"
```

### Programmatic Access

```python
from parser import ITQuizParser

parser = ITQuizParser()

# Get all questions
questions = parser.get_all_questions()

# Get statistics
stats = parser.get_statistics()
print(f"Total: {stats['total_questions']}")
```

### Force Reparse

Delete the cache and reparse:
```bash
rm questions_cache.json
python parser.py
```

## 📁 File Structure

```
it_quiz_app/
├── app.py                    # Flask quiz application
├── parser.py                 # PDF parser
├── questions_cache.json      # Parsed questions cache (122 questions included!)
├── quiz_questions.json       # Simplified format for app
├── templates/
│   └── index.html           # Web interface
├── requirements.txt         # Python dependencies
├── README.md               # Full documentation
├── PARSER_README.md        # Parser documentation
├── start_windows.bat       # Quick start (Windows)
├── start_mac_linux.sh      # Quick start (Mac/Linux)
└── .env.example            # Environment template
```

## 🎯 Key Features

### Parser
- ✅ Automatic question detection
- ✅ Answer extraction
- ✅ Explanation parsing
- ✅ Hash-based caching (only reparse changed files)
- ✅ Image marker detection
- ✅ Duplet question handling
- ✅ Statistics reporting

### Quiz App
- ✅ 60-second countdown timer
- ✅ Visual progress bar
- ✅ Armenian language UI
- ✅ AI-powered answer checking (Claude)
- ✅ Instant feedback
- ✅ Detailed explanations
- ✅ Comprehensive statistics
- ✅ Random question selection

## 🐛 Troubleshooting

### "No questions available"
```bash
# Run the parser first
python parser.py
```

### "Could not load questions"
```bash
# Check if cache exists
ls -l questions_cache.json

# If missing, run parser
python parser.py
```

### API Key Errors
```bash
# Verify it's set
echo $ANTHROPIC_API_KEY  # Mac/Linux
echo %ANTHROPIC_API_KEY%  # Windows

# Set it again
export ANTHROPIC_API_KEY=sk-...
```

### Parser Errors
```bash
# Check PDF files are readable
ls -l /mnt/user-data/uploads/

# Check PyMuPDF is installed
pip list | grep PyMuPDF
```

## 💡 Tips

1. **Run parser after adding PDFs** - It only takes seconds
2. **Cache is incremental** - Only changed files are reparsed
3. **Backup your cache** - It saves parsing time
4. **Review statistics** - See what was extracted
5. **Test with a few questions** - Before a full quiz session

## 📞 Support

- **Flask docs**: https://flask.palletsprojects.com/
- **Anthropic docs**: https://docs.anthropic.com/
- **PyMuPDF docs**: https://pymupdf.readthedocs.io/

## ✨ What's New in This Version

- **Full PDF Parser**: Automatically extracts all questions from PDFs
- **122 Pre-loaded Questions**: From your competition documents
- **Hash-based Caching**: Only reparse when files change
- **Smart Detection**: Finds questions, answers, explanations, image markers
- **Statistics**: Detailed breakdown of parsed content
- **Duplet Support**: Handles multi-part questions
- **Auto-loading**: Quiz app loads from cache automatically

Enjoy your quiz training! 🦉
