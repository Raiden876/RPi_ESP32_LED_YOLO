@echo off
REM Quick Start Script for Windows
echo ========================================
echo Raspberry Pi LED Control - Quick Start
echo ========================================
echo.

REM Check if virtual environment exists
if not exist "venv\" (
    echo Creating virtual environment...
    python -m venv venv
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Check if requirements are installed
echo Checking dependencies...
pip list | findstr Flask >nul
if errorlevel 1 (
    echo Installing Flask server requirements...
    pip install -r requirements_server.txt
)

echo.
echo ========================================
echo Starting Flask Web Server...
echo ========================================
echo Web interface will be available at:
echo   http://localhost:5000
echo.
echo Press Ctrl+C to stop the server
echo ========================================
echo.

python app.py
