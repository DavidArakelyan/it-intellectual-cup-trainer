from flask import Flask, render_template, request, jsonify, session
import os
import random
import re
from datetime import datetime
import anthropic
import json
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
app.secret_key = os.urandom(24)

# Get API key from environment
api_key = os.environ.get("ANTHROPIC_API_KEY")

# Clean up API key (remove any whitespace/newlines that might have been introduced)
if api_key:
    api_key = api_key.strip().replace('\n', '').replace('\r', '')

# Validate API key
if not api_key:
    print("\n" + "="*60)
    print("ERROR: ANTHROPIC_API_KEY not found!")
    print("="*60)
    print("\nPlease set your Anthropic API key:")
    print("  1. Create a .env file in the project root")
    print("  2. Add: ANTHROPIC_API_KEY=your_api_key_here")
    print("\nOr set it as an environment variable:")
    print("  export ANTHROPIC_API_KEY=your_api_key_here")
    print("="*60)
    print("\nThe app will run but Claude API features will not work.")
    print("Answer checking will fall back to simple string comparison.")
    print("="*60 + "\n")
    client = None
else:
    # Validate API key format
    if not api_key.startswith('sk-ant-'):
        print(f"\n⚠ Warning: API key format looks incorrect (should start with 'sk-ant-')")
        print(f"   Key starts with: {api_key[:10]}...")
        print("   Answer checking will fall back to simple string comparison.\n")
        client = None
    else:
        # Initialize Anthropic client
        try:
            client = anthropic.Anthropic(api_key=api_key)
            # Test the API key by making a simple validation call
            print("✓ Anthropic API key loaded successfully")
            print(f"  Key length: {len(api_key)} characters")
            print(f"  Key preview: {api_key[:20]}...{api_key[-10:]}")
        except anthropic.AuthenticationError as e:
            print(f"\n⚠ Warning: Invalid API key - Authentication failed")
            print(f"   Please verify your ANTHROPIC_API_KEY in .env file")
            print(f"   Make sure the key is on a single line without line breaks")
            print("   Answer checking will fall back to simple string comparison.\n")
            client = None
        except Exception as e:
            print(f"\n⚠ Warning: Error initializing Anthropic client: {e}")
            print("Answer checking will fall back to simple string comparison.\n")
            client = None

# Store questions in memory
questions_db = []

def load_questions_from_cache():
    """Load questions from the parser cache"""
    global questions_db
    
    cache_file = "questions_cache.json"
    
    if os.path.exists(cache_file):
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                cache = json.load(f)
            
            # Extract all questions from all files
            for filepath, data in cache.items():
                questions = data.get('questions', [])
                for q in questions:
                    # Convert to quiz format
                    question_data = {
                        'question': q['question'],
                        'answer': q['answer'],
                        'explanation': q.get('explanation', ''),
                        'source': filepath,
                        'question_number': q['question_number'],
                        'has_image_marker': q.get('has_image_marker', False)
                    }
                    questions_db.append(question_data)
            
            print(f"✓ Loaded {len(questions_db)} questions from cache")
            return True
            
        except Exception as e:
            print(f"Error loading questions from cache: {e}")
            return False
    else:
        print(f"Cache file not found: {cache_file}")
        print("Run parser.py first to generate the cache")
        return False

@app.route('/')
def index():
    """Render the main page"""
    session['questions_answered'] = 0
    session['correct_answers'] = 0
    session['total_time'] = 0
    session['quiz_active'] = False
    return render_template('index.html')

@app.route('/start_quiz', methods=['POST'])
def start_quiz():
    """Start a new quiz session"""
    session['questions_answered'] = 0
    session['correct_answers'] = 0
    session['total_time'] = 0
    session['quiz_active'] = True
    session['start_time'] = datetime.now().isoformat()
    return jsonify({'status': 'success'})

@app.route('/get_question', methods=['GET'])
def get_question():
    """Get a random question"""
    if not questions_db:
        return jsonify({'error': 'No questions available'}), 404
    
    question = random.choice(questions_db)
    return jsonify({
        'question': question['question'],
        'id': questions_db.index(question)
    })

@app.route('/check_answer', methods=['POST'])
def check_answer():
    """Check user's answer using Claude"""
    data = request.json
    user_answer = data.get('answer', '').strip()
    question_id = data.get('question_id')
    time_spent = data.get('time_spent', 0)
    timer_expired = data.get('timer_expired', False)
    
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
        # Use Claude to evaluate the answer if available, otherwise use fallback
        is_correct = False
        message = None  # Will be set by evaluation or fallback
        
        # Only evaluate with Claude if we have an answer
        if client:
            # Use Claude to evaluate the answer
            prompt = f"""Համեմատիր օգտատիրոջ պատասխանը ճիշտ պատասխանի հետ։

Հարց: {question_data['question']}

Ճիշտ պատասխան: {correct_answer}

Օգտատիրոջ պատասխան: {user_answer}

Գնահատիր՝ արդյոք օգտատիրոջ պատասխանը ըստ էության համապատասխանում է ճիշտ պատասխանին։ 
Պատասխանիր միայն "CORRECT" կամ "INCORRECT" բառով, առանց որևէ այլ բացատրության։"""

            try:
                response = client.messages.create(
                    model="claude-sonnet-4-20250514",
                    max_tokens=10,
                    messages=[
                        {"role": "user", "content": prompt}
                    ]
                )
                
                evaluation = response.content[0].text.strip().upper()
                is_correct = 'CORRECT' in evaluation
                
            except anthropic.AuthenticationError as e:
                print(f"Error: Invalid API key. Please check your ANTHROPIC_API_KEY in .env file")
                print(f"Details: {e}")
                # Fallback to simple string comparison
                is_correct = user_answer.lower().strip() in correct_answer.lower() or correct_answer.lower() in user_answer.lower().strip()
            except anthropic.APIError as e:
                # Handle API errors (overloaded, rate limits, etc.)
                error_type = getattr(e, 'type', 'unknown')
                if 'overloaded' in str(e).lower() or error_type == 'overloaded_error':
                    print(f"Claude API is temporarily overloaded. Using fallback evaluation.")
                elif 'rate_limit' in str(e).lower() or error_type == 'rate_limit_error':
                    print(f"Claude API rate limit reached. Using fallback evaluation.")
                else:
                    print(f"Claude API error: {e}")
                # Fallback to simple string comparison
                is_correct = user_answer.lower().strip() in correct_answer.lower() or correct_answer.lower() in user_answer.lower().strip()
            except Exception as e:
                # Handle any other errors
                error_str = str(e)
                if '529' in error_str or 'overloaded' in error_str.lower():
                    print(f"Claude API is temporarily unavailable (overloaded). Using fallback evaluation.")
                else:
                    print(f"Error calling Claude API: {e}")
                # Fallback to simple string comparison
                is_correct = user_answer.lower().strip() in correct_answer.lower() or correct_answer.lower() in user_answer.lower().strip()
        else:
            # Fallback to simple string comparison when Claude is not available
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
    # Load questions from cache
    if not load_questions_from_cache():
        print("\n" + "="*60)
        print("ERROR: Could not load questions!")
        print("="*60)
        print("\nPlease run parser.py first to generate the questions cache:")
        print("  python parser.py")
        print("\nThis will parse all PDF files and create questions_cache.json")
        print("="*60)
        exit(1)
    
    app.run(debug=True, host='0.0.0.0', port=5003)
