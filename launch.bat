@echo off
REM Launch script for AI Tech Trend Agent on Windows
REM Make sure Python is installed and added to PATH

setlocal
cd /d "%~dp0"

echo Launching AI Tech Trend Agent...

set "PY_CMD="
py -3 --version >nul 2>&1
if %errorlevel%==0 set "PY_CMD=py -3"

if not defined PY_CMD (
    python --version >nul 2>&1
    if %errorlevel%==0 set "PY_CMD=python"
)

if not defined PY_CMD (
    echo.
    echo Error: Python was not found. Install Python and add it to PATH.
    pause
    exit /b 1
)

%PY_CMD% main.py

if errorlevel 1 (
    echo.
    echo Error: Failed to start the application.
    echo Interpreter used: %PY_CMD%
    pause
)
