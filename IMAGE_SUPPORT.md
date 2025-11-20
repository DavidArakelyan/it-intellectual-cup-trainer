# Image Support Documentation

## Overview

The IT Intellectual Cup Quiz application now supports extracting and displaying images from PDF questionnaires. Images are automatically extracted during PDF parsing and displayed alongside questions.

## How It Works

### 1. Parser Side (parser.py)

**Image Extraction:**
- Uses PyMuPDF (fitz) to extract all images from PDF pages
- Saves images to `static/images/{pdf_name}/` directory
- Generates unique filenames: `page_{page_num}_img_{img_index}.{ext}`
- Stores relative paths in the question cache

**Image Linking:**
- Automatically links images to questions based on page numbers
- Searches for "Հարց {number}" to identify question pages
- Handles multi-page questions (links images from current and next page if question continues)

**Directory Structure:**
```
static/
└── images/
    ├── questionnaire1/
    │   ├── page_1_img_1.png
    │   ├── page_2_img_1.jpg
    │   └── page_3_img_1.png
    └── questionnaire2/
        ├── page_1_img_1.png
        └── page_5_img_1.jpg
```

### 2. Backend Side (app.py)

**Static File Serving:**
- Flask configured to serve files from `static/` directory
- Images accessible via `/static/images/{pdf_name}/{filename}`

**API Response:**
- `/get_question` endpoint returns:
  ```json
  {
    "question": "Question text",
    "images": ["images/pdf_name/page_1_img_1.png"],
    "has_image_marker": true,
    "id": 0
  }
  ```

### 3. Frontend Side (templates/index.html)

**Image Display:**
- Images displayed in a dedicated container below the question
- Responsive sizing (max-width: 100%)
- Multiple images displayed side-by-side
- Automatic error handling (hides broken images)
- Rounded corners and shadows for better appearance

**CSS Styling:**
```css
.question-images img {
    max-width: 100%;
    height: auto;
    margin: 10px;
    border-radius: 8px;
    box-shadow: 0 3px 10px rgba(0, 0, 0, 0.15);
}

.question-images.multiple-images img {
    max-width: calc(50% - 20px);  /* Side by side for multiple images */
}
```

## Usage

### Parsing PDFs with Images

```bash
# Parse PDFs and extract images
python parser.py --directory uploads

# Or using the helper script
./parse.sh
```

The parser will:
1. Extract all text and images from PDFs
2. Save images to `static/images/`
3. Link images to appropriate questions
4. Update the cache with image references

### Viewing Images in Quiz

Images are automatically displayed when:
1. A question has associated images in the cache
2. The image files exist in the `static/images/` directory
3. The quiz loads that question

## Image Detection

The parser marks questions as having images if the question text contains markers like:
- `բաշխանյութ` (handout)
- `նկար` (picture)
- `պատկեր` (image)
- `ձեզ տրված` (given to you)
- `ուշադրություն, հարցի մեջ` (attention, in the question)
- `ձեր առջև` (before you)

## Supported Image Formats

PyMuPDF supports common image formats:
- PNG
- JPEG/JPG
- GIF
- BMP
- TIFF

## Cache Format

Questions with images in `questions_cache.json`:

```json
{
  "question_number": 5,
  "question": "Նկարում պատկերված է...",
  "answer": "Պատասխան",
  "explanation": "Բացատրություն",
  "has_image_marker": true,
  "images": [
    "images/questionnaire_2023/page_3_img_1.png",
    "images/questionnaire_2023/page_3_img_2.jpg"
  ]
}
```

## Troubleshooting

### Images Not Displaying

1. **Check if images were extracted:**
   ```bash
   ls -la static/images/
   ```

2. **Verify cache has image paths:**
   ```bash
   cat questions_cache.json | grep -A 5 "has_image_marker.*true"
   ```

3. **Check browser console for errors:**
   - Open Developer Tools (F12)
   - Look for 404 errors or failed image loads

### Re-extract Images

To force re-extraction of images:

```bash
# Delete cache to force reparse
rm questions_cache.json

# Delete existing images
rm -rf static/images/*

# Re-parse PDFs
python parser.py --directory uploads
```

### Missing Images

If some images are missing:
- PDFs might be scanned/image-based (no extractable images)
- Images might be embedded as vector graphics
- OCR might be needed for scanned documents

## Performance Considerations

- Images are loaded lazily by the browser
- Each image is cached by the browser after first load
- Large images may slow down page load
- Consider optimizing/compressing images if needed

## Security

- Images are served from `static/` directory
- Flask static file serving is used (secure by default)
- No user-uploaded images (only extracted from PDFs)
- Image paths are validated and scoped to `static/images/`

## Future Enhancements

Possible improvements:
- Image optimization/compression during extraction
- Thumbnail generation for large images
- Lightbox/zoom functionality for image viewing
- Image caching strategies
- Support for embedded diagrams and charts

