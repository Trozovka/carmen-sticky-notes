# Puts a "Carmen Sticky Notes" shortcut on the Desktop. It starts the app from this folder with Python.
# The app does not start with Windows. You start it yourself with the shortcut.
#
# Run once in Windows PowerShell: .\create-desktop-shortcut.ps1

$ErrorActionPreference = "Stop"

$repoRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$mainScript = Join-Path $repoRoot "main.py"
$iconFile = Join-Path $repoRoot "assets\carmen.ico"

# pythonw.exe is Python without the black console window.
$found = Get-Command pythonw.exe -ErrorAction SilentlyContinue
if ($found) {
    $pythonw = $found.Source
} else {
    $pythonw = Get-ChildItem (Join-Path $env:LOCALAPPDATA "Programs\Python\Python3*\pythonw.exe") -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1 -ExpandProperty FullName
}
if (-not $pythonw) {
    throw "pythonw.exe was not found. Install Python 3.12 or newer for Windows first."
}

$desktopDir = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktopDir "Carmen Sticky Notes.lnk"

$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = $pythonw
$shortcut.Arguments = "`"$mainScript`""
$shortcut.WorkingDirectory = $repoRoot
$shortcut.IconLocation = $iconFile
$shortcut.Description = "Carmen Sticky Notes, notes that stay on your desktop"
$shortcut.Save()

Write-Host "Desktop shortcut created: $shortcutPath"
Write-Host "Double-click it to start Carmen Sticky Notes."
