# Flask Session Isolation Explained

## How Sessions Are Isolated

Flask sessions are isolated based on **session cookies** that are automatically managed by Flask. Here's how it works:

### 1. Session Cookie Mechanism

- **Each browser/client** receives a unique session identifier stored in a cookie
- The cookie name is typically `session` (configurable)
- Flask automatically creates a new session cookie for each new visitor
- The session cookie is **cryptographically signed** using `app.secret_key` to prevent tampering

### 2. Session Identification

When a user visits the application:
1. Flask checks if they have a valid session cookie
2. If no cookie exists, Flask creates a new session and sends a cookie to the browser
3. If a cookie exists, Flask validates the signature and loads that session's data
4. Each subsequent request includes the session cookie, allowing Flask to identify the user

### 3. Current Implementation

In this application:
- **Session storage**: Client-side (data stored in signed cookie)
- **Secret key**: Generated randomly on each server restart (`os.urandom(24)`)
- **Session data**: Stored in `session` dictionary, accessible via `session['key']`

### 4. What Gets Isolated Per Session

Each user session maintains its own:
- `question_index` - Current question position (for regular mode)
- `llm_provider` - Selected LLM provider
- `llm_api_key` - User's API key
- `llm_model` - Selected model
- `question_mode` - Random or regular mode
- `selected_sources` - Chosen PDF sources
- `reading_time` - Reading timer setting
- `answer_time` - Answer timer setting
- `questions_answered` - Quiz statistics
- `correct_answers` - Quiz statistics
- `total_time` - Quiz statistics
- `quiz_active` - Quiz state
- `start_time` - Quiz start timestamp

### 5. Limitations of Current Implementation

**Important**: The current implementation uses `os.urandom(24)` for the secret key, which means:
- ✅ Sessions work correctly while the server is running
- ❌ Sessions are **lost on server restart** (new secret key = invalid old cookies)
- ❌ Sessions are **not persistent** across server restarts

### 6. How to Verify Session Isolation

You can test multi-session support by:
1. Opening the app in multiple browsers (Chrome, Firefox, Safari)
2. Opening the app in multiple incognito/private windows
3. Each will have a separate session cookie and isolated state

### 7. Session Cookie Details

- **Name**: `session` (default Flask session cookie name)
- **Path**: `/` (available to all routes)
- **HttpOnly**: Yes (prevents JavaScript access for security)
- **Secure**: No (set to True in production with HTTPS)
- **SameSite**: Lax (CSRF protection)

### 8. Security Considerations

- Session cookies are **signed** (not encrypted by default)
- Sensitive data like API keys are stored in session cookies
- For production, consider:
  - Using server-side sessions (Flask-Session)
  - Enabling cookie encryption
  - Using a persistent secret key
  - Enabling Secure and HttpOnly flags

