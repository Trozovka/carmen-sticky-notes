; Inno Setup script: wraps the folder build (dist\KantanNotes, made by
; KantanNotes.spec) into one installer, KantanNotesSetup.exe. This is the
; only file that goes into a release. An installed program starts at once;
; the one-file exe of 2.0.0 unpacked itself on every start.
;
;     "D:\InnoSetup\ISCC.exe" installer.iss
;
; Result: installer_output\KantanNotesSetup.exe
[Setup]
; Made once for Kantan Notes 2.1.0. Windows knows the installed program by
; this value: with the same AppId a later version updates the program in
; place (one entry in "Apps"). Never change it.
AppId={{B521AA0F-45BC-466C-924E-73EA27DF0772}
AppName=Kantan Notes
AppVersion=2.1.0
AppVerName=Kantan Notes 2.1.0
AppPublisher=John Winsome Munar
AppPublisherURL=https://captainmunar.com
AppSupportURL=https://captainmunar.com
DefaultDirName={autopf}\Kantan Notes
DefaultGroupName=Kantan Notes
UninstallDisplayIcon={app}\KantanNotes.exe
UninstallDisplayName=Kantan Notes
VersionInfoVersion=2.1.0
Compression=lzma2
SolidCompression=yes
OutputDir=installer_output
OutputBaseFilename=KantanNotesSetup
SetupIconFile=assets\app.ico
PrivilegesRequired=admin
DisableProgramGroupPage=yes
; The page that asks for the folder is always shown, so the user can
; choose another drive (D: for example) and not only the C: default.
DisableDirPage=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; The running program holds this name (see stickynotes\knock.py). Setup and
; the uninstaller ask the user to quit Kantan Notes first, so no file is in use.
AppMutex=KantanNotes.Running
CloseApplications=no

; On an update the bundled libraries are cleared first, so no file of an
; older version stays in the folder. The notes are NOT in this folder: they
; are in %LOCALAPPDATA%\Kantan Notes and are never touched by Setup or by
; the uninstaller.
[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"

[Files]
Source: "dist\KantanNotes\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "assets\fonts\OFL.txt"; DestDir: "{app}"; DestName: "FONT-LICENCE-JetBrains-Mono.txt"; Flags: ignoreversion

[Icons]
Name: "{group}\Kantan Notes"; Filename: "{app}\KantanNotes.exe"
Name: "{autodesktop}\Kantan Notes"; Filename: "{app}\KantanNotes.exe"

[Run]
Filename: "{app}\KantanNotes.exe"; Description: "Start Kantan Notes"; Flags: nowait postinstall skipifsilent
