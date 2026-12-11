# Builds Carmen Sticky Notes: first the program folder, then the installer.
# Run in Windows PowerShell, from the folder of this file: .\build-exe.ps1
#
# Result 1: dist\CarmenStickyNotes\CarmenStickyNotes.exe      (the program, with the folder _internal beside it)
# Result 2: installer_output\CarmenStickyNotesSetup.exe (the installer; this is the file to share)
#
# The installer needs Inno Setup 6. Its compiler is looked for in D:\InnoSetup and in Program Files.

python -m pip install --quiet --disable-pip-version-check pyinstaller
python -m PyInstaller --noconfirm --clean CarmenStickyNotes.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }
Write-Host "Built: dist\CarmenStickyNotes\CarmenStickyNotes.exe"

$iscc = @("D:\InnoSetup\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) {
    Write-Host "Inno Setup was not found, so no installer was made. The program folder is ready."
    exit 0
}
& $iscc installer.iss
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed." }
Write-Host "Built: installer_output\CarmenStickyNotesSetup.exe"
