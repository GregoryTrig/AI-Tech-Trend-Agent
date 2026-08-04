@REM Setup script for AI Tech Trend Agent
@REM Run this once to install all dependencies
@REM For Windows users

@echo off
echo =============================================================
echo AI Tech Trend Agent - Setup Script for Windows
echo =============================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo.
    echo Please download and install Python from: https://www.python.org/downloads/
    echo IMPORTANT: Check "Add Python to PATH" during installation!
    echo.
    pause
    exit /b 1
)

echo [1/2] Python found. Installing dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if errorlevel 1 (
    echo ERROR: Failed to install dependencies
    echo Please check your internet connection and try again
    pause
    exit /b 1
)

echo.
echo [2/2] Setup complete!
echo.
echo Next steps:
echo ─────────────────────────────────────────────────────────
echo 1. Install Ollama from: https://ollama.ai
echo    OR LM Studio from: https://lmstudio.ai
echo.
echo 2. Start your AI server:
echo    - Ollama: ollama serve
echo    - LM Studio: Start the app and load a model
echo.
echo 3. Run the application:
echo    - launch.bat
echo    - Or: python main.py
echo.
echo 4. Configure AI endpoint in the app settings if needed
echo ─────────────────────────────────────────────────────────
echo.
pause
