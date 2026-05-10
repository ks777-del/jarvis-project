#define MyAppName "JarvisAI"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Jarvis"
#define MyAppExeName "JarvisAI.exe"

[Setup]
AppId={{8C57D6D8-8E8E-4A8F-8F30-7F1C1A4B1234}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\{#MyAppName}
DisableDirPage=no
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=no
WizardStyle=modern
Compression=lzma
SolidCompression=yes
OutputDir=installer_output
OutputBaseFilename=JarvisAI_Setup
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Types]
Name: "full"; Description: "Full installation"
Name: "custom"; Description: "Custom installation"; Flags: iscustom

[Components]
Name: "core"; Description: "Core Engine"; Types: full custom; Flags: fixed
Name: "voice"; Description: "Voice System"; Types: full custom
Name: "webui"; Description: "Web UI"; Types: full custom
Name: "games"; Description: "Mini Games"; Types: full custom
Name: "codegen"; Description: "Code Engine"; Types: full custom
Name: "pccontrol"; Description: "PC Control"; Types: full custom
Name: "autostart"; Description: "Auto Start"; Types: full custom
Name: "ollama"; Description: "Ollama (Phi)"; Types: full custom

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked
Name: "startmenuicon"; Description: "Create a Start menu shortcut"; Flags: checkedonce

[Files]
Source: "dist\JarvisAI.exe"; DestDir: "{app}"; Flags: ignoreversion; Components: core
Source: "games\*"; DestDir: "{app}\games"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: games
Source: "ui\*"; DestDir: "{app}\ui"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: webui
Source: "modules\*"; DestDir: "{app}\modules"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: core
Source: "executables\*"; DestDir: "{app}\executables"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: core
Source: "outputs\presentations\*"; DestDir: "{app}\outputs\presentations"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: core
Source: "*.json"; DestDir: "{app}"; Flags: ignoreversion; Components: core
Source: ".env.example"; DestDir: "{app}"; Flags: ignoreversion; Components: core

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: startmenuicon
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "JarvisAI"; ValueData: """{app}\{#MyAppExeName}"""; Flags: uninsdeletevalue; Components: autostart

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch JarvisAI"; Flags: nowait postinstall skipifsilent
