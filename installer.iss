; Inno Setup script: wraps the folder build (dist\CarmenStickyNotes, made by
; CarmenStickyNotes.spec) into one installer, CarmenStickyNotesSetup.exe. This
; is the only file that goes into a release. An installed program starts at once;
; the one-file exe of 2.0.0 unpacked itself on every start.
;
;     "D:\InnoSetup\ISCC.exe" installer.iss
;
; Result: installer_output\CarmenStickyNotesSetup.exe
[Setup]
; Made once for version 2.1.0. Windows knows the installed program by this
; value: with the same AppId a later version updates the program in place (one
; entry in "Apps"), also over Munar Notes 2.2.0. Never change it.
AppId={{B521AA0F-45BC-466C-924E-73EA27DF0772}
AppName=Carmen Sticky Notes
AppVersion=2.3.0
AppVerName=Carmen Sticky Notes 2.3.0
AppPublisher=John Winsome Munar
AppPublisherURL=https://captainmunar.com
AppSupportURL=https://captainmunar.com
DefaultDirName={autopf}\Carmen Sticky Notes
DefaultGroupName=Carmen Sticky Notes
UninstallDisplayIcon={app}\CarmenStickyNotes.exe
UninstallDisplayName=Carmen Sticky Notes
VersionInfoVersion=2.3.0
VersionInfoDescription=Carmen Sticky Notes Setup
VersionInfoProductName=Carmen Sticky Notes
VersionInfoCopyright=Copyright (C) 2026 John Winsome Munar
Compression=lzma2
SolidCompression=yes
OutputDir=installer_output
OutputBaseFilename=CarmenStickyNotesSetup
SetupIconFile=assets\carmen.ico
WizardSmallImageFile=assets\installer\carmen-icon-light-55.bmp,assets\installer\carmen-icon-light-69.bmp,assets\installer\carmen-icon-light-83.bmp,assets\installer\carmen-icon-light-110.bmp,assets\installer\carmen-icon-light-138.bmp
PrivilegesRequired=admin
DisableProgramGroupPage=yes
; The Start menu entry is always "Carmen Sticky Notes", also over a copy that
; was installed under an old name.
UsePreviousGroup=no
; The page that asks for the folder is always shown, so the user can
; choose another drive (D: for example) and not only the C: default.
; Over Munar Notes the folder offered is the one beside it, with the new
; name (see InitializeWizard below).
DisableDirPage=no
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
; The running program holds one of these names (see stickynotes\knock.py).
; Setup and the uninstaller ask the user to quit the program first, so no file
; is in use. The second name is the one Munar Notes 2.2.0 holds.
AppMutex=CarmenStickyNotes.Running,MunarNotes.Running
CloseApplications=no

; On an update the bundled libraries are cleared first, so no file of an
; older version stays in the folder. The notes are NOT in this folder: they
; are in %LOCALAPPDATA%\Carmen Sticky Notes and are never touched by Setup or
; by the uninstaller.
[InstallDelete]
Type: filesandordirs; Name: "{app}\_internal"
; Installed over Munar Notes 2.2.0: its program file and its shortcuts go, so
; only Carmen Sticky Notes is left. Its notes folder is not touched.
Type: files; Name: "{app}\MunarNotes.exe"
Type: files; Name: "{autodesktop}\Munar Notes.lnk"
Type: filesandordirs; Name: "{autoprograms}\Munar Notes"

[Files]
Source: "dist\CarmenStickyNotes\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion
Source: "LICENSE"; DestDir: "{app}"; DestName: "LICENSE.txt"; Flags: ignoreversion
Source: "assets\fonts\OFL.txt"; DestDir: "{app}"; DestName: "FONT-LICENCE-JetBrains-Mono.txt"; Flags: ignoreversion
Source: "assets\logo\NUNITO-OFL.txt"; DestDir: "{app}"; DestName: "FONT-LICENCE-Nunito.txt"; Flags: ignoreversion

[Icons]
Name: "{group}\Carmen Sticky Notes"; Filename: "{app}\CarmenStickyNotes.exe"
Name: "{autodesktop}\Carmen Sticky Notes"; Filename: "{app}\CarmenStickyNotes.exe"

[Run]
Filename: "{app}\CarmenStickyNotes.exe"; Description: "Start Carmen Sticky Notes"; Flags: nowait postinstall skipifsilent

[Code]
// Munar Notes 2.2.0 was installed in a folder named "Munar Notes" (D:\Munar Notes
// on the author's computer). Setup offers the folder beside it with the new name,
// D:\Carmen Sticky Notes, and after the install takes away the program files left
// in the old folder. Only the files Munar Notes put there are deleted, then the
// folder if it is empty. The notes are never in that folder.
var
  OldMunarDir: String;

function EndsWithMunarFolder(Dir: String): Boolean;
begin
  Result := CompareText(ExtractFileName(RemoveBackslashUnlessRoot(Dir)), 'Munar Notes') = 0;
end;

procedure InitializeWizard();
begin
  OldMunarDir := '';
  if (WizardForm.PrevAppDir <> '') and EndsWithMunarFolder(WizardForm.PrevAppDir)
     and FileExists(AddBackslash(WizardForm.PrevAppDir) + 'MunarNotes.exe') then
  begin
    OldMunarDir := RemoveBackslashUnlessRoot(WizardForm.PrevAppDir);
    WizardForm.DirEdit.Text := AddBackslash(ExtractFilePath(OldMunarDir)) + 'Carmen Sticky Notes';
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  NewDir: String;
begin
  if (CurStep = ssPostInstall) and (OldMunarDir <> '') then
  begin
    NewDir := RemoveBackslashUnlessRoot(ExpandConstant('{app}'));
    if CompareText(NewDir, OldMunarDir) <> 0 then
    begin
      DeleteFile(OldMunarDir + '\MunarNotes.exe');
      DelTree(OldMunarDir + '\_internal', True, True, True);
      DeleteFile(OldMunarDir + '\unins000.exe');
      DeleteFile(OldMunarDir + '\unins000.dat');
      DeleteFile(OldMunarDir + '\LICENSE.txt');
      DeleteFile(OldMunarDir + '\FONT-LICENCE-JetBrains-Mono.txt');
      RemoveDir(OldMunarDir);
    end;
  end;
end;
