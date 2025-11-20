from flask import Flask, render_template, request, jsonify, session
import os
import random
import re
import hashlib
from datetime import datetime
import json
from pathlib import Path
from dotenv import load_dotenv
from llm_providers import get_llm_provider, LLMProvider

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__, static_folder='static', static_url_path='/static')
app.secret_key = os.urandom(24)

# Global cache of all questions (read-only, shared across sessions)
_all_questions_cache = None
_cache_file_hash = None

def load_all_questions_from_cache():
    """Load all questions from cache (called once at startup)"""
    global _all_questions_cache, _cache_file_hash
    
    cache_file = "questions_cache.json"
    
    if os.path.exists(cache_file):
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                cache = json.load(f)
            
            _all_questions_cache = []
            # Extract all questions from all sources
            for filepath, data in cache.items():
                questions = data.get('questions', [])
                for q in questions:
                    question_data = {
                        'question': q['question'],
                        'answer': q['answer'],
                        'explanation': q.get('explanation', ''),
                        'source': filepath,
                        'question_number': q['question_number'],
                        'has_image_marker': q.get('has_image_marker', False)
                    }
                    _all_questions_cache.append(question_data)
            
            # Calculate hash of cache file for change detection
            with open(cache_file, 'rb') as f:
                _cache_file_hash = hashlib.md5(f.read()).hexdigest()
            
            print(f"✓ Loaded {len(_all_questions_cache)} questions from cache")
            return True
            
        except Exception as e:
            print(f"Error loading questions from cache: {e}")
            return False
    else:
        print(f"Cache file not found: {cache_file}")
        print("Run parser.py first to generate the cache")
        return False

def get_questions_for_session(sources=None):
    """Get filtered questions for a specific session based on selected sources"""
    global _all_questions_cache
    
    if _all_questions_cache is None:
        return []
    
    if not sources:
        # Return all questions if no sources specified
        return _all_questions_cache.copy()
    
    # Filter by selected sources
    filtered = [q for q in _all_questions_cache if q['source'] in sources]
    return filtered

def get_available_sources():
    """Get list of available question sources from cache"""
    cache_file = "questions_cache.json"
    sources = []
    
    if os.path.exists(cache_file):
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                cache = json.load(f)
            sources = list(cache.keys())
        except Exception as e:
            print(f"Error reading cache: {e}")
    
    return sources

def get_llm_from_session() -> LLMProvider:
    """Get LLM provider from session settings"""
    provider_name = session.get('llm_provider', 'anthropic')
    api_key = session.get('llm_api_key', '')
    model = session.get('llm_model', '')
    
    kwargs = {}
    if model:
        kwargs['model'] = model
    
    provider = get_llm_provider(provider_name, api_key=api_key, **kwargs)
    return provider

@app.route('/')
def index():
    """Render the main page"""
    session['questions_answered'] = 0
    session['correct_answers'] = 0
    session['total_time'] = 0
    session['quiz_active'] = False
    return render_template('index.html')

@app.route('/config')
def config():
    """Render the configuration page"""
    sources = get_available_sources()
    return render_template('config.html', sources=sources)

@app.route('/api/config', methods=['GET'])
def get_config():
    """Get current configuration"""
    return jsonify({
        'llm_provider': session.get('llm_provider', 'anthropic'),
        'llm_api_key': session.get('llm_api_key', ''),
        'llm_model': session.get('llm_model', ''),
        'question_mode': session.get('question_mode', 'random'),
        'selected_sources': session.get('selected_sources', []),
        'reading_time': session.get('reading_time', 5),
        'answer_time': session.get('answer_time', 60),
    })

@app.route('/api/config', methods=['POST'])
def save_config():
    """Save configuration"""
    data = request.json
    
    session['llm_provider'] = data.get('llm_provider', 'anthropic')
    session['llm_api_key'] = data.get('llm_api_key', '')
    session['llm_model'] = data.get('llm_model', '')
    session['question_mode'] = data.get('question_mode', 'random')
    session['selected_sources'] = data.get('selected_sources', [])
    session['reading_time'] = int(data.get('reading_time', 5))
    session['answer_time'] = int(data.get('answer_time', 60))
    
    # Reset question index for this session when config changes
    session['question_index'] = 0
    
    return jsonify({'status': 'success'})

@app.route('/api/sources', methods=['GET'])
def get_sources():
    """Get available question sources"""
    sources = get_available_sources()
    return jsonify({'sources': sources})

@app.route('/start_quiz', methods=['POST'])
def start_quiz():
    """Start a new quiz session"""
    session['questions_answered'] = 0
    session['correct_answers'] = 0
    session['total_time'] = 0
    session['quiz_active'] = True
    session['start_time'] = datetime.now().isoformat()
    session['question_index'] = 0  # Per-session question index
    return jsonify({'status': 'success'})

@app.route('/get_question', methods=['GET'])
def get_question():
    """Get a question based on mode (random or regular)"""
    # Get questions filtered by this session's selected sources
    selected_sources = session.get('selected_sources', [])
    questions_db = get_questions_for_session(selected_sources if selected_sources else None)
    
    if not questions_db:
        return jsonify({'error': 'No questions available'}), 404
    
    question_mode = session.get('question_mode', 'random')
    
    # Initialize question_index for this session if not exists
    if 'question_index' not in session:
        session['question_index'] = 0
    
    if question_mode == 'regular':
        # Sequential mode - use per-session index
        question_index = session.get('question_index', 0)
        question = questions_db[question_index % len(questions_db)]
        session['question_index'] = (question_index + 1) % len(questions_db)
    else:
        # Random mode
        question = random.choice(questions_db)
    
    # Store question ID in session for answer checking
    question_id = questions_db.index(question)
    session['current_question_id'] = question_id
    session['current_questions_db_size'] = len(questions_db)
    
    return jsonify({
        'question': question['question'],
        'images': question.get('images', []),
        'has_image_marker': question.get('has_image_marker', False),
        'id': question_id
    })

@app.route('/check_answer', methods=['POST'])
def check_answer():
    """Check user's answer using selected LLM provider"""
    data = request.json
    user_answer = data.get('answer', '').strip()
    question_id = data.get('question_id')
    time_spent = data.get('time_spent', 0)
    timer_expired = data.get('timer_expired', False)
    
    # Get questions filtered by this session's selected sources
    selected_sources = session.get('selected_sources', [])
    questions_db = get_questions_for_session(selected_sources if selected_sources else None)
    
    if not questions_db:
        return jsonify({'error': 'No questions available'}), 404
    
    if question_id >= len(questions_db):
        return jsonify({'error': 'Invalid question'}), 400
    
    question_data = questions_db[question_id]
    correct_answer = question_data['answer']
    explanation = question_data.get('explanation', '')
    
    # If timer expired and answer is empty, mark as incorrect immediately
    if timer_expired and not user_answer:
        is_correct = False
        message = 'Ժամանակը ավարտվեց, և պատասխան չտրվեց։'
    elif not user_answer:
        # Empty answer (but not from timer expiry) is also incorrect
        is_correct = False
        message = 'Պատասխան չտրվեց։'
    else:
        # Use LLM to evaluate the answer if available, otherwise use fallback
        is_correct = False
        message = None  # Will be set by evaluation or fallback
        
        # Get LLM provider from session
        llm_provider = get_llm_from_session()
        
        if llm_provider and llm_provider.is_available():
            is_correct, error_msg = llm_provider.evaluate_answer(
                question_data['question'],
                correct_answer,
                user_answer
            )
            if error_msg:
                print(f"LLM error: {error_msg}")
                # Fallback to string comparison on error
                is_correct = user_answer.lower().strip() in correct_answer.lower() or correct_answer.lower() in user_answer.lower().strip()
        else:
            # Fallback to simple string comparison when LLM is not available
            is_correct = user_answer.lower().strip() in correct_answer.lower() or correct_answer.lower() in user_answer.lower().strip()
    
    # Update session statistics
    session['questions_answered'] = session.get('questions_answered', 0) + 1
    session['total_time'] = session.get('total_time', 0) + time_spent
    
    # Set success/failure message if not already set (for empty answers)
    if message is None:
        if is_correct:
            message = random.choice([
                'Հրաշալի! Շատ ճիշտ է!',
                'Գերազանց! Ճիշտ պատասխան!',
                'Սքանչելի! Դուք ճիշտ եք պատասխանել!',
                'Մոլորիկ! Ճիշտ է!',
                'Bravo! Ճիշտ պատասխան!'
            ])
        else:
            message = random.choice([
                'Ցավոք, սխալ է։',
                'Ոչ ճիշտ պատասխան։',
                'Սխալ է, բայց խրախուսող էր փորձը։',
                'Չէ, այդպես չէ։ Բայց լավ փորձ էր!'
            ])
    
    if is_correct:
        session['correct_answers'] = session.get('correct_answers', 0) + 1
    
    return jsonify({
        'is_correct': is_correct,
        'message': message,
        'correct_answer': correct_answer,
        'explanation': explanation,
        'user_answer': user_answer
    })

@app.route('/end_quiz', methods=['POST'])
def end_quiz():
    """End the quiz and return statistics"""
    questions_answered = session.get('questions_answered', 0)
    correct_answers = session.get('correct_answers', 0)
    total_time = session.get('total_time', 0)
    
    percentage = (correct_answers / questions_answered * 100) if questions_answered > 0 else 0
    avg_time = (total_time / questions_answered) if questions_answered > 0 else 0
    
    session['quiz_active'] = False
    
    return jsonify({
        'questions_answered': questions_answered,
        'correct_answers': correct_answers,
        'wrong_answers': questions_answered - correct_answers,
        'percentage': round(percentage, 1),
        'total_time': round(total_time, 1),
        'avg_time': round(avg_time, 1)
    })

if __name__ == '__main__':
    # Load all questions from cache at startup (shared across all sessions)
    if not load_all_questions_from_cache():
        print("\n" + "="*60)
        print("ERROR: Could not load questions!")
        print("="*60)
        print("\nPlease run parser.py first to generate the questions cache:")
        print("  python parser.py")
        print("\nThis will parse all PDF files and create questions_cache.json")
        print("="*60)
        exit(1)
    
    print("\n" + "="*60)
    print("✓ Multi-session support enabled")
    print("  Each user session has isolated state")
    print("="*60 + "\n")
    
    app.run(debug=True, host='0.0.0.0', port=5005)
