' Create_Shortcut.vbs
' This script creates a desktop shortcut to run the AI Tech Trend Agent
' Right-click this file and select "Open with" > "Windows Script Host"

Dim objShell, strDesktop, objLink
Set objShell = CreateObject("WScript.Shell")
strDesktop = objShell.SpecialFolders("Desktop")

' Get the current directory
Dim fso, currentDir
Set fso = CreateObject("Scripting.FileSystemObject")
currentDir = fso.GetParentFolderName(WScript.ScriptFullName)

' Create the shortcut
Set objLink = objShell.CreateShortcut(strDesktop & "\AI Tech Trend Agent.lnk")
objLink.TargetPath = currentDir & "\run_silent.vbs"
objLink.WorkingDirectory = currentDir
objLink.Description = "AI Tech Trend Agent - Find trending tech topics"
objLink.IconLocation = currentDir & "\main.py"
objLink.Save

' Display success message
MsgBox "Shortcut created on Desktop!", vbInformation, "Success"
