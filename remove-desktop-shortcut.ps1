# Removes the Desktop shortcut made by create-desktop-shortcut.ps1.
# It also removes the shortcuts of the old names, "Munar Notes" and "Simple Sticky Notes", if they are still there.
# Run in Windows PowerShell: .\remove-desktop-shortcut.ps1

$desktopDir = [Environment]::GetFolderPath("Desktop")
$removed = $false

foreach ($name in @("Carmen Sticky Notes.lnk", "Munar Notes.lnk", "Simple Sticky Notes.lnk")) {
    $shortcutPath = Join-Path $desktopDir $name
    if (Test-Path $shortcutPath) {
        Remove-Item $shortcutPath
        Write-Host "Removed: $shortcutPath"
        $removed = $true
    }
}

if (-not $removed) {
    Write-Host "No Carmen Sticky Notes shortcut was found on the Desktop."
}
