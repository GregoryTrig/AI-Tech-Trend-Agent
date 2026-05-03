REM Run AI Tech Trend Agent without showing console window
REM To use: Create a shortcut to this file or run it directly
REM Alternative method: Use the launch.bat or launch.ps1 scripts

CreateObject("WScript.Shell").Run "python main.py", 0, True
