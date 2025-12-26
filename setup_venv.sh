#!/bin/bash
# Automatic virtual environment setup script

echo "============================================================"
echo "Setting up Virtual Environment"
echo "============================================================"
echo

# Check if venv already exists
if [ -d "venv" ]; then
    echo "✓ Virtual environment already exists"
    echo
    echo "To activate it:"
    echo "  source venv/bin/activate"
    echo
    echo "Then run:"
    echo "  ./run.sh"
    echo "  Or: python web.py"
    exit 0
fi

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv

if [ $? -ne 0 ]; then
    echo "❌ Error: Failed to create virtual environment"
    echo "   Make sure python3-venv is installed:"
    echo "   sudo apt install python3-venv"
    exit 1
fi

echo "✓ Virtual environment created"
echo

# Activate and install dependencies
echo "Activating virtual environment and installing dependencies..."
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt

if [ $? -ne 0 ]; then
    echo "❌ Error: Failed to install dependencies"
    exit 1
fi

echo
echo "============================================================"
echo "Setup Complete!"
echo "============================================================"
echo
echo "To run the app:"
echo "  1. Activate virtual environment:"
echo "     source venv/bin/activate"
echo
echo "  2. Run the app:"
echo "     ./run.sh"
echo "     Or: python web.py"
echo
echo "Or use the run script:"
echo "  ./run.sh"
echo


