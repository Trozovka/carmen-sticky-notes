# Builds "Kantan Notes.exe". The exe runs by itself; Python is not needed on the other computer.
# Run in Windows PowerShell, from the folder of this file: .\build-exe.ps1
# Result: dist\Kantan Notes.exe

$ErrorActionPreference = "Stop"

python -m pip install --quiet pyinstaller
python -m PyInstaller --onefile --windowed --icon assets\app.ico --add-data "assets\fonts;assets\fonts" --add-data "assets\app.ico;assets" --add-data "assets\app-icon-512.png;assets" --name "Kantan Notes" main.py

Write-Host "Built: dist\Kantan Notes.exe"
