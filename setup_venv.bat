@echo off
REM Automatic virtual environment setup script for Windows

echo ============================================================
echo Setting up Virtual Environment
echo ============================================================
echo.

REM Check if venv already exists
if exist "venv\" (
    echo Virtual environment already exists
    echo.
    echo To activate it:
    echo   venv\Scripts\activate
    echo.
    echo Then run:
    echo   run.bat
    echo   Or: python web.py
    exit /b 0
)

REM Create virtual environment
echo Creating virtual environment...
python -m venv venv

if errorlevel 1 (
    echo Error: Failed to create virtual environment
    echo    Make sure Python is installed and in PATH
    echo    Download from: https://www.python.org/downloads/
    exit /b 1
)

echo Virtual environment created
echo.

REM Activate and install dependencies
echo Activating virtual environment and installing dependencies...
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt

if errorlevel 1 (
    echo Error: Failed to install dependencies
    exit /b 1
)

echo.
echo ============================================================
echo Setup Complete!
echo ============================================================
echo.
echo To run the app:
echo   1. Activate virtual environment:
echo      venv\Scripts\activate
echo.
echo   2. Run the app:
echo      run.bat
echo      Or: python web.py
echo.
echo Or use the run script:
echo   run.bat
echo.

