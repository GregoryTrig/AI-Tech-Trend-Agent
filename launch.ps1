# Launch script for AI Tech Trend Agent on Windows (PowerShell)
# Usage: .\launch.ps1

Write-Host "Launching AI Tech Trend Agent..." -ForegroundColor Cyan
Set-Location -Path $PSScriptRoot

$pythonCmd = $null

if (Get-Command py -ErrorAction SilentlyContinue) {
    $pythonCmd = "py"
    $pythonArgs = @("-3", "main.py")
} elseif (Get-Command python -ErrorAction SilentlyContinue) {
    $pythonCmd = "python"
    $pythonArgs = @("main.py")
} else {
    Write-Host "Error: Python is not installed or not in PATH" -ForegroundColor Red
    Write-Host "Please install Python and make sure it's added to your PATH" -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "Using interpreter: $pythonCmd" -ForegroundColor Green

# Run the application
& $pythonCmd @pythonArgs

if ($LASTEXITCODE -ne 0) {
    Write-Host "Error: The application exited with error code $LASTEXITCODE" -ForegroundColor Red
    Read-Host "Press Enter to exit"
}
