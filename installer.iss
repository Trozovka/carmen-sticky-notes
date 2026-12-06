; Inno Setup script: wraps the folder build (dist\MunarNotes, made by
; MunarNotes.spec) into one installer, MunarNotesSetup.exe. This is the
; only file that goes into a release. An installed program starts at once;
; the one-file exe of 2.0.0 unpacked itself on every start.
;
;     "D:\InnoSetup\ISCC.exe" installer.iss
;
; Result: installer_output\MunarNotesSetup.exe
[Setup]
; Made once for version 2.1.0 (then named Kantan Notes). Windows knows the installed program by
; this value: with the same AppId a later version updates the program in
; place (one entry in "Apps"). Never change it.
AppId={{B521AA0F-45BC-466C-924E-73EA27DF0772}
AppName=Munar Notes
AppVersion=2.2.0
AppVerName=Munar Notes 2.2.0
AppPublisher=John Winsome Munar
AppPublisherURL=https://captainmunar.com
AppSupportURL=https://captainmunar.com
DefaultDirName={autopf}\Munar Notes
DefaultGroupName=Munar Notes
UninstallDisplayIcon={app}\MunarNotes.exe
UninstallDisplayName=Munar Notes
VersionInfoVersion=2.2.0
VersionInfoDescription=Munar Notes Setup
VersionInfoProductName=Munar Notes
VersionInfoCopyright=Copyright (C) 2026 John Winsome Munar
Compression=lzma2
SolidCompression=yes
OutputDir=installer_output
OutputBaseFilename=MunarNotesSetup
SetupIconFile=assets\app.ico
PrivilegesRequired=admin
DisableProgramGroupPage=yes
; The Start menu folder is always "Munar Notes", also over a copy that was
; installed under the old name.
UsePreviousGroup=no
; The page that asks for the folder is always shown, so the user can
; choose another drive (D: for example) and not only the C: default.
DisableDirPage=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; The running program holds this name (see stickynotes\knock.py). Setup and
; the uninstaller ask the user to quit Munar Notes first, so no file is in use.
; The second name is the one version 2.1.0 held, when it was named Kantan Notes.
AppMutex=MunarNotes.Running,KantanNotes.Running
CloseApplications=no

; On an update the bundled libraries are cleared first, so no file of an
; older version stays in the folder. The notes are NOT in this folder: they
; are in %LOCALAPPDATA%\Munar Notes and are never touched by Setup or by
; the uninstaller.
[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
; Installed over version 2.1.0 (Kantan Notes): its program file and its
; shortcuts go, so only Munar Notes is left.
Type: files; Name: "{app}\KantanNotes.exe"
Type: files; Name: "{autodesktop}\Kantan Notes.lnk"
Type: filesandordirs; Name: "{autoprograms}\Kantan Notes"

[Files]
Source: "dist\MunarNotes\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "assets\fonts\OFL.txt"; DestDir: "{app}"; DestName: "FONT-LICENCE-JetBrains-Mono.txt"; Flags: ignoreversion

[Icons]
Name: "{group}\Munar Notes"; Filename: "{app}\MunarNotes.exe"
Name: "{autodesktop}\Munar Notes"; Filename: "{app}\MunarNotes.exe"

[Run]
Filename: "{app}\MunarNotes.exe"; Description: "Start Munar Notes"; Flags: nowait postinstall skipifsilent
