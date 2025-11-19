@echo off
echo ====================================
echo IT Intellectual Cup - Quiz App
echo ====================================
echo.

REM Check if virtual environment exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
)

echo Activating virtual environment...
call venv\Scripts\activate

echo Installing requirements...
pip install -r requirements.txt

echo.
echo ====================================
echo IMPORTANT: Set your API key!
echo ====================================
echo.
echo Please set your Anthropic API key:
set /p api_key="Enter your API key: "
set ANTHROPIC_API_KEY=%api_key%

echo.
echo Starting the application...
echo.
echo Open your browser and go to: http://localhost:5000
echo.
echo Press Ctrl+C to stop the server
echo.

python app.py

pause
