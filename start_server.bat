@echo off
echo ================================
echo PDF OCR API Server
echo ================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python from https://www.python.org
    pause
    exit /b 1
)

echo Starting API server on http://localhost:8000
echo.
echo Press Ctrl+C to stop the server
echo ================================
echo.

REM Start the server
python api.py

pause
