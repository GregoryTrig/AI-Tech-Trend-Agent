# Launch script for AI Tech Trend Agent on Windows (PowerShell)
# Usage: .\launch.ps1

Write-Host "Launching AI Tech Trend Agent..." -ForegroundColor Cyan

# Check if Python is available
try {
    $pythonPath = (Get-Command python -ErrorAction Stop).Source
    Write-Host "Found Python at: $pythonPath" -ForegroundColor Green
} catch {
    Write-Host "Error: Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python and make sure it's added to your PATH" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

# Run the application
python main.py

if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: The application exited with error code $LASTEXITCODE" -ForegroundColor Red
    Read-Host "Press Enter to exit"
}
