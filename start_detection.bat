@echo off
REM Start YOLO Detection Script for Windows
echo ========================================
echo Starting YOLO Person Detection...
echo ========================================
echo.

REM Activate virtual environment
call venv\Scripts\activate.bat

REM Check if YOLO requirements are installed
pip list | findstr ultralytics >nul
if errorlevel 1 (
    echo Installing YOLO requirements...
    pip install -r requirements_yolo.txt
)

echo.
echo ========================================
echo YOLO Detection Starting...
echo ========================================
echo.
echo Instructions:
echo - Press 'q' to quit
echo - Press 's' to take a screenshot
echo.
echo Make sure to enable "Auto Detection Mode"
echo in the web interface at http://localhost:5000
echo ========================================
echo.

python yolo_detection.py
