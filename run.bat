@echo off
REM Simple run script for Windows that handles virtual environment automatically
REM Runs the web UI by default

REM Check if we're in a virtual environment
if "%VIRTUAL_ENV%"=="" (
    REM Not in venv, check if venv exists
    if exist "venv\" (
        echo Activating virtual environment...
        call venv\Scripts\activate.bat
    ) else (
        echo Virtual environment not found!
        echo.
        echo Run setup first:
        echo   setup_venv.bat
        echo.
        echo Or create manually:
        echo   python -m venv venv
        echo   venv\Scripts\activate
        echo   pip install -r requirements.txt
        exit /b 1
    )
)

REM Run the web app
python web.py

