; INNO SETUP SCRIPT FOR DATLY
; Produces Output\Datly_Setup.exe (WhatsApp-ready Windows installer)
; Automatically places the "Datly" shortcut with its custom icon on the client's Desktop.

[Setup]
AppName=Datly
AppVersion=2.0
AppPublisher=Datly
DefaultDirName={autopf}\Datly
DefaultGroupName=Datly
OutputDir=Output
OutputBaseFilename=Datly_Setup
Compression=lzma2/ultra64
SolidCompression=yes
SetupIconFile=datly_logo.ico
UninstallDisplayIcon={app}\Datly.exe
PrivilegesRequired=lowest
WizardStyle=modern

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
; Checked by default so the client ALWAYS gets "Datly" on their Desktop!
Name: "desktopicon"; Description: "Créer un raccourci Datly sur le Bureau"; GroupDescription: "Icônes supplémentaires :"

[Files]
Source: "dist\Datly\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "datly_logo.ico"; DestDir: "{app}"; Flags: ignoreversion
Source: "datly_logo.png"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Datly"; Filename: "{app}\Datly.exe"; IconFilename: "{app}\datly_logo.ico"
Name: "{autodesktop}\Datly"; Filename: "{app}\Datly.exe"; IconFilename: "{app}\datly_logo.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\Datly.exe"; Description: "Lancer Datly"; Flags: nowait postinstall skipifsilent
