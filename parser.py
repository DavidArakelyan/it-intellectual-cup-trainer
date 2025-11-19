import os
import re
import json
import hashlib
import argparse
from pathlib import Path
from typing import Dict, List, Optional
import fitz  # PyMuPDF

class ITQuizParser:
    """Parser for IT Intellectual Cup questionnaire PDFs"""
    
    def __init__(self, cache_file: str = "questions_cache.json"):
        self.cache_file = cache_file
        self.cache = self._load_cache()
    
    def _load_cache(self) -> Dict:
        """Load existing cache from file"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading cache: {e}")
                return {}
        return {}
    
    def _save_cache(self):
        """Save cache to file"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, ensure_ascii=False, indent=2)
            print(f"Cache saved to {self.cache_file}")
        except Exception as e:
            print(f"Error saving cache: {e}")
    
    def _calculate_file_hash(self, filepath: str) -> str:
        """Calculate SHA256 hash of file"""
        sha256_hash = hashlib.sha256()
        with open(filepath, "rb") as f:
            for byte_block in iter(lambda: f.read(4096), b""):
                sha256_hash.update(byte_block)
        return sha256_hash.hexdigest()
    
    def _needs_reparse(self, filepath: str) -> bool:
        """Check if file needs to be reparsed based on hash"""
        current_hash = self._calculate_file_hash(filepath)
        
        if filepath in self.cache:
            cached_hash = self.cache[filepath].get('hash', '')
            return current_hash != cached_hash
        
        return True
    
    def _extract_text_from_pdf(self, filepath: str) -> str:
        """Extract text from PDF file"""
        try:
            doc = fitz.open(filepath)
            text = ""
            for page in doc:
                text += page.get_text()
            doc.close()
            return text
        except Exception as e:
            print(f"Error extracting text from {filepath}: {e}")
            return ""
    
    def _detect_image_markers(self, text: str) -> bool:
        """Detect if question references an image/diagram"""
        image_markers = [
            'բաշխանյութ',
            'նկար',
            'պատկեր',
            'ձեզ տրված',
            'ուշադրություն, հարցի մեջ',
            'ձեր առջև'
        ]
        text_lower = text.lower()
        return any(marker in text_lower for marker in image_markers)
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize text"""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text)
        # Remove leading/trailing whitespace
        text = text.strip()
        # Fix common OCR issues
        text = text.replace('՝', ':')
        text = text.replace('․', '.')
        return text
    
    def _parse_questions(self, text: str) -> List[Dict]:
        """Parse questions from text"""
        questions = []
        
        # Pattern to match questions with their numbers
        # Matches: "Հարց 1.", "Հարց 2․", "Հարց 13.", etc.
        question_pattern = r'Հարց\s+(\d+)[\.։](.+?)(?=Հարց\s+\d+[\.։]|\Z)'
        
        matches = re.finditer(question_pattern, text, re.DOTALL)
        
        for match in matches:
            question_num = match.group(1)
            question_block = match.group(2)
            
            # Extract answer
            # Pattern ensures "Պատասխան" or "Պատ" is a standalone marker, not part of a word
            # Negative lookahead ensures it's NOT followed by a letter (Armenian or Latin)
            # Then requires punctuation or whitespace before capturing the answer
            answer_pattern = r'Պատ(?:ասխան)?(?![Ա-Ֆա-ֆa-zA-Z])(?:[՝:։\.]|\s+)(.+?)(?=Մեկն|Աղբյուր|Հարց|\Z)'
            answer_match = re.search(answer_pattern, question_block, re.DOTALL)
            
            if answer_match:
                # Question text is everything before the answer
                question_text = question_block[:answer_match.start()].strip()
                answer_text = answer_match.group(1).strip()
                
                # Extract explanation (if exists)
                # Pattern ensures "Մեկնաբանություն" or "Մեկն" is a standalone marker, not part of a word
                explanation = ""
                explanation_pattern = r'Մեկն(?:աբանություն)?(?![Ա-Ֆա-ֆa-zA-Z])(?:[՝:։\.]|\s+)(.+?)(?=Աղբյուր|Հարց|\Z)'
                explanation_match = re.search(explanation_pattern, question_block, re.DOTALL)
                
                if explanation_match:
                    explanation = explanation_match.group(1).strip()
                
                # Clean all text
                question_text = self._clean_text(question_text)
                answer_text = self._clean_text(answer_text)
                explanation = self._clean_text(explanation)
                
                # Check for image markers
                has_image = self._detect_image_markers(question_text)
                
                # Only add if we have both question and answer
                if question_text and answer_text:
                    question_data = {
                        "question_number": int(question_num),
                        "question": question_text,
                        "answer": answer_text,
                        "explanation": explanation if explanation else None,
                        "has_image_marker": has_image,
                        "images": []  # Placeholder for future image extraction
                    }
                    questions.append(question_data)
        
        return questions
    
    def _handle_duplet_questions(self, questions: List[Dict]) -> List[Dict]:
        """Handle special duplet questions that have multiple parts"""
        processed = []
        i = 0
        
        while i < len(questions):
            q = questions[i]
            
            # Check if this is a duplet question
            if 'դուպլետ' in q['question'].lower() or 'երկու հարց' in q['question'].lower():
                # Try to split the answer into parts
                answer_parts = re.split(r'[աբ]\)', q['answer'])
                if len(answer_parts) > 1:
                    # This is a multi-part question
                    q['is_duplet'] = True
                    q['answer_parts'] = []
                    for idx, part in enumerate(answer_parts[1:], 1):  # Skip first empty part
                        q['answer_parts'].append({
                            'part': chr(96 + idx),  # a, b, c...
                            'answer': self._clean_text(part)
                        })
            
            processed.append(q)
            i += 1
        
        return processed
    
    def parse_pdf(self, filepath: str) -> Dict:
        """Parse a single PDF file"""
        print(f"\nParsing: {filepath}")
        
        # Check if we need to reparse
        if not self._needs_reparse(filepath):
            print(f"✓ Using cached version (hash matches)")
            return self.cache[filepath]
        
        print(f"⟳ Parsing file (new or changed)")
        
        # Calculate file hash
        file_hash = self._calculate_file_hash(filepath)
        
        # Extract text from PDF
        text = self._extract_text_from_pdf(filepath)
        
        if not text:
            print(f"✗ No text extracted from {filepath}")
            return None
        
        # Parse questions
        questions = self._parse_questions(text)
        
        # Handle special question types
        questions = self._handle_duplet_questions(questions)
        
        # Sort questions by number
        questions.sort(key=lambda x: x['question_number'])
        
        print(f"✓ Found {len(questions)} questions")
        
        # Create result structure
        result = {
            "hash": file_hash,
            "filename": os.path.basename(filepath),
            "parsed_date": None,  # Will be set when saved
            "total_questions": len(questions),
            "questions": questions
        }
        
        return result
    
    def parse_directory(self, directory: str, pattern: str = "*.pdf") -> Dict:
        """Parse all PDF files in a directory"""
        directory_path = Path(directory)
        pdf_files = list(directory_path.glob(pattern))
        
        print(f"\nFound {len(pdf_files)} PDF files to process")
        print("=" * 60)
        
        updated = False
        
        for pdf_file in pdf_files:
            filepath = str(pdf_file)
            result = self.parse_pdf(filepath)
            
            if result:
                # Use relative path as key
                rel_path = f"questions/{pdf_file.name}"
                
                # Check if this is different from cache
                if rel_path not in self.cache or result['hash'] != self.cache[rel_path].get('hash'):
                    self.cache[rel_path] = result
                    updated = True
        
        if updated:
            self._save_cache()
            print("\n" + "=" * 60)
            print("✓ Cache updated successfully")
        else:
            print("\n" + "=" * 60)
            print("✓ All files up to date (no changes)")
        
        return self.cache
    
    def get_all_questions(self) -> List[Dict]:
        """Get all questions from cache as a flat list"""
        all_questions = []
        
        for filepath, data in self.cache.items():
            questions = data.get('questions', [])
            for q in questions:
                q_copy = q.copy()
                q_copy['source_file'] = filepath
                all_questions.append(q_copy)
        
        return all_questions
    
    def get_statistics(self) -> Dict:
        """Get statistics about parsed questions"""
        stats = {
            'total_files': len(self.cache),
            'total_questions': 0,
            'questions_with_explanations': 0,
            'questions_with_images': 0,
            'files': {}
        }
        
        for filepath, data in self.cache.items():
            questions = data.get('questions', [])
            file_stats = {
                'total': len(questions),
                'with_explanation': 0,
                'with_images': 0
            }
            
            for q in questions:
                stats['total_questions'] += 1
                
                if q.get('explanation'):
                    stats['questions_with_explanations'] += 1
                    file_stats['with_explanation'] += 1
                
                if q.get('has_image_marker'):
                    stats['questions_with_images'] += 1
                    file_stats['with_images'] += 1
            
            stats['files'][filepath] = file_stats
        
        return stats
    
    def export_for_quiz_app(self, output_file: str = "quiz_questions.json"):
        """Export questions in format ready for quiz application"""
        all_questions = self.get_all_questions()
        
        # Format for quiz app
        quiz_format = []
        for q in all_questions:
            quiz_format.append({
                'question': q['question'],
                'answer': q['answer'],
                'explanation': q.get('explanation', ''),
                'source': q['source_file'],
                'question_number': q['question_number']
            })
        
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(quiz_format, f, ensure_ascii=False, indent=2)
        
        print(f"\n✓ Exported {len(quiz_format)} questions to {output_file}")
        return output_file


def main():
    """Main function to demonstrate usage"""
    # Set up command-line arguments
    arg_parser = argparse.ArgumentParser(
        description='Parse IT Quiz PDF files and generate question cache',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Parse PDFs from default uploads/ directory
  python parser.py
  
  # Parse PDFs from a specific directory
  python parser.py --directory /path/to/pdfs
  
  # Parse a single PDF file
  python parser.py --file path/to/file.pdf
        """
    )
    arg_parser.add_argument(
        '-d', '--directory',
        type=str,
        default='uploads',
        help='Directory containing PDF files to parse (default: uploads/)'
    )
    arg_parser.add_argument(
        '-f', '--file',
        type=str,
        help='Parse a single PDF file instead of a directory'
    )
    arg_parser.add_argument(
        '-c', '--cache',
        type=str,
        default='questions_cache.json',
        help='Cache file path (default: questions_cache.json)'
    )
    arg_parser.add_argument(
        '-o', '--output',
        type=str,
        default='quiz_questions.json',
        help='Output file for quiz app (default: quiz_questions.json)'
    )
    
    args = arg_parser.parse_args()
    
    # Initialize parser
    parser = ITQuizParser(cache_file=args.cache)
    
    # Parse single file or directory
    if args.file:
        # Parse single file
        if not os.path.exists(args.file):
            print(f"Error: File not found: {args.file}")
            return None
        
        print("Starting PDF parsing...")
        print("=" * 60)
        
        result = parser.parse_pdf(args.file)
        
        if result:
            # Save cache
            parser._save_cache()
            
            # Export for quiz app
            parser.export_for_quiz_app(args.output)
            
            print("\n" + "=" * 60)
            print("STATISTICS")
            print("=" * 60)
            print(f"File: {result['filename']}")
            print(f"Total questions: {result['total_questions']}")
            print("=" * 60)
            print("✓ Parsing complete!")
            print("=" * 60)
        
        return result
    else:
        # Parse directory
        uploads_dir = args.directory
        
        if not os.path.exists(uploads_dir):
            print(f"Error: Directory not found: {uploads_dir}")
            print(f"\nPlease create the directory or specify a different path:")
            print(f"  mkdir -p {uploads_dir}")
            print(f"  # Or use: python parser.py --directory /path/to/pdfs")
            return None
        
        print("Starting PDF parsing...")
        print("=" * 60)
        print(f"Scanning directory: {os.path.abspath(uploads_dir)}")
        
        # Parse all PDFs
        cache = parser.parse_directory(uploads_dir)
        
        # Get statistics
        stats = parser.get_statistics()
        
        print("\n" + "=" * 60)
        print("STATISTICS")
        print("=" * 60)
        print(f"Total files parsed: {stats['total_files']}")
        print(f"Total questions: {stats['total_questions']}")
        print(f"Questions with explanations: {stats['questions_with_explanations']}")
        print(f"Questions with image markers: {stats['questions_with_images']}")
        
        if stats['files']:
            print("\nPer-file breakdown:")
            for filepath, file_stats in stats['files'].items():
                print(f"\n  {filepath}:")
                print(f"    - Total questions: {file_stats['total']}")
                print(f"    - With explanations: {file_stats['with_explanation']}")
                print(f"    - With images: {file_stats['with_images']}")
        
        # Export for quiz app
        parser.export_for_quiz_app(args.output)
        
        print("\n" + "=" * 60)
        print("✓ Parsing complete!")
        print("=" * 60)
        
        return cache


if __name__ == "__main__":
    main()