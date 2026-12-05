# Removes the Desktop shortcut made by create-desktop-shortcut.ps1.
# It also removes the shortcut of the old name, "Simple Sticky Notes", if it is still there.
# Run in Windows PowerShell: .\remove-desktop-shortcut.ps1

$desktopDir = [Environment]::GetFolderPath("Desktop")
$removed = $false

foreach ($name in @("Kantan Notes.lnk", "Simple Sticky Notes.lnk")) {
    $shortcutPath = Join-Path $desktopDir $name
    if (Test-Path $shortcutPath) {
        Remove-Item $shortcutPath
        Write-Host "Removed: $shortcutPath"
        $removed = $true
    }
}

if (-not $removed) {
    Write-Host "No Kantan Notes shortcut was found on the Desktop."
}
