#!/bin/bash

echo "===================================="
echo "IT Intellectual Cup - Quiz App"
echo "===================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

echo "Activating virtual environment..."
source venv/bin/activate

echo "Installing requirements..."
pip install -r requirements.txt

echo ""
echo "===================================="
echo "API Key Configuration"
echo "===================================="
echo ""

# Check if .env file exists and has API key
if [ -f ".env" ] && grep -q "ANTHROPIC_API_KEY=" .env && ! grep -q "^#.*ANTHROPIC_API_KEY" .env; then
    echo "✓ Found API key in .env file"
    export $(grep -v '^#' .env | grep ANTHROPIC_API_KEY | xargs)
else
    echo "⚠ No API key found in .env file"
    echo ""
    read -p "Enter your Anthropic API key (or press Enter to skip): " api_key
    if [ ! -z "$api_key" ]; then
        export ANTHROPIC_API_KEY=$api_key
        echo ""
        echo "To save this key for future use, add it to .env file:"
        echo "  echo 'ANTHROPIC_API_KEY=$api_key' >> .env"
    else
        echo ""
        echo "⚠ No API key provided. Claude API features will not work."
        echo "   Answer checking will use simple string comparison."
    fi
fi

echo ""
echo "Starting the application..."
echo ""
echo "Open your browser and go to: http://localhost:5003"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python app.py
