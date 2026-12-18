; TAPO Live Viewer Installer (Inno Setup)
; Build with: iscc installer.iss

[Setup]
AppName=TAPO Live Viewer
AppVersion=1.30
AppPublisher=Spellstack Studios
DefaultDirName={autopf}\TAPO Live Viewer
DefaultGroupName=TAPO Live Viewer
OutputBaseFilename=TAPO-Live-Viewer-Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Files]
Source: "dist\TAPO-Live-Viewer.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\TAPO Live Viewer"; Filename: "{app}\TAPO-Live-Viewer.exe"
Name: "{autodesktop}\TAPO Live Viewer"; Filename: "{app}\TAPO-Live-Viewer.exe"

[Run]
Filename: "{app}\TAPO-Live-Viewer.exe"; Description: "Launch TAPO Live Viewer"; Flags: nowait postinstall skipifsilent
