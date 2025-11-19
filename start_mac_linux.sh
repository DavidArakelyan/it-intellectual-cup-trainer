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
echo "IMPORTANT: Set your API key!"
echo "===================================="
echo ""
read -p "Enter your Anthropic API key: " api_key
export ANTHROPIC_API_KEY=$api_key

echo ""
echo "Starting the application..."
echo ""
echo "Open your browser and go to: http://localhost:5000"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python app.py
