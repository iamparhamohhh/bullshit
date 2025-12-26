#!/bin/bash
# Simple run script that handles virtual environment automatically
# Runs the web UI by default

# Check if we're in a virtual environment
if [ -z "$VIRTUAL_ENV" ]; then
    # Not in venv, check if venv exists
    if [ -d "venv" ]; then
        echo "Activating virtual environment..."
        source venv/bin/activate
    else
        echo "❌ Virtual environment not found!"
        echo
        echo "Run setup first:"
        echo "  ./setup_venv.sh"
        echo
        echo "Or create manually:"
        echo "  python3 -m venv venv"
        echo "  source venv/bin/activate"
        echo "  pip install -r requirements.txt"
        exit 1
    fi
fi

# Run the web app
python web.py


