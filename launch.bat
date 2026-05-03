@echo off
REM Launch script for AI Tech Trend Agent on Windows
REM Make sure Python is installed and added to PATH

echo Launching AI Tech Trend Agent...
python main.py

if errorlevel 1 (
    echo.
    echo Error: Failed to start the application.
    echo Make sure Python is installed and in your PATH.
    pause
)
